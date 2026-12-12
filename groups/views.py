import datetime
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.contrib.auth.decorators import login_required
from django.core.exceptions import SuspiciousOperation, ValidationError
from django.core.validators import URLValidator
from django.db.models import (
    Case,
    CharField,
    Count,
    OuterRef,
    Q,
    Subquery,
    Value,
    When,
)
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from shortener.utils import generate_short_url
from users.models import User

from .emails import send_invitation_email
from .forms import DescriptionForm, EventTimeForm
from .models import (
    ICON_CLASS_RE,
    Group,
    GroupEvent,
    GroupEventRSVP,
    GroupMember,
    GroupMessage,
    GroupMessageImage,
    ToolboxItem,
)
from .sms import send_text_message


def _valid_tz(name):
    if not name:
        return None
    try:
        return ZoneInfo(name)
    except (OSError, ZoneInfoNotFoundError, ValueError):
        return None


def _group_tz(group):
    return _valid_tz(getattr(group, "timezone", "")) or timezone.get_current_timezone()


_http_url_validator = URLValidator(schemes=["http", "https"])


def _parse_event_time(raw, tz):
    raw = raw.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%m/%d/%Y %I:%M %p"):
        try:
            return timezone.make_aware(datetime.datetime.strptime(raw, fmt), tz)
        except ValueError:
            continue
    raise ValueError(f"Unrecognized event_time format: {raw!r}")


@login_required
def create_group(request):
    if request.method == "POST":
        browser_tz = _valid_tz(request.POST.get("timezone", ""))
        group = Group(
            name=request.POST["name"],
            description=request.POST["description"],
            # image=request.FILES["group_image"],
            venue=request.POST["venue"],
            owner=request.user,
            timezone=str(browser_tz) if browser_tz else "",
        )
        group.save()
        event_tz = browser_tz or timezone.get_current_timezone()
        group_member = GroupMember(
            user=request.user, is_admin=True, owner=True, group=group
        )
        group_member.save()
        for index in range(len(request.POST.getlist("event_name[]"))):
            raw_event_time = request.POST.getlist("event_time[]")[index]
            event_time = (
                _parse_event_time(raw_event_time, event_tz)
                if raw_event_time
                else None
            )
            event = GroupEvent(
                name=request.POST.getlist("event_name[]")[index],
                event_time=event_time,
                instructions=request.POST.getlist("event_instructions[]")[index],
                venue_name=request.POST.getlist("event_venue_name[]")[index],
                venue_address=request.POST.getlist("event_venue_address[]")[index],
                venue_map_link=request.POST.getlist("event_venue_map[]")[index],
                group=group,
            )
            event.save()

        return redirect("dashboard")
    return render(
        request,
        "create_group.html",
        {"event_time_form": EventTimeForm(), "description_form": DescriptionForm()},
    )


@login_required
def edit_group(request, group_id):
    group = Group.objects.filter(id=group_id).first()
    group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if group_member and group_member.is_admin:
        group_members = group.members.filter(is_deleted=False).all()
        events = group.events.all().order_by("event_time")
        toolbox_items = group.toolbox_items.all()
        if request.method == "POST":
            form_tz = _group_tz(group)
            browser_tz = _valid_tz(request.POST.get("timezone", ""))
            if browser_tz:
                group.timezone = str(browser_tz)
            # group.image = request.FILES["group_image"]
            group.description = request.POST["description"]
            group.venue = request.POST["venue"]
            group.save()
            event_tz = _group_tz(group)

            for index in range(len(request.POST.getlist("event_name[]"))):
                raw_event_time = request.POST.getlist("event_time[]")[index]
                event_id_raw = request.POST.getlist("event_id[]")[index]
                is_new_event = not event_id_raw or event_id_raw == "0"
                event_time = (
                    _parse_event_time(
                        raw_event_time, event_tz if is_new_event else form_tz
                    )
                    if raw_event_time
                    else None
                )
                if is_new_event:
                    # New event: "0"/"" is the frontend sentinel
                    # (static/js/add_event.js); no UUID-pk row can match it.
                    event = GroupEvent(
                        name=request.POST.getlist("event_name[]")[index],
                        event_time=event_time,
                        instructions=request.POST.getlist("event_instructions[]")[
                            index
                        ],
                        venue_name=request.POST.getlist("event_venue_name[]")[index],
                        venue_address=request.POST.getlist("event_venue_address[]")[
                            index
                        ],
                        venue_map_link=request.POST.getlist("event_venue_map[]")[index],
                        group=group,
                    )
                    event.save()
                else:
                    # Existing event: id must be a valid UUID and must belong
                    # to this group; 404 immediately instead of skipping rows.
                    try:
                        event_id = uuid.UUID(event_id_raw)
                    except ValueError:
                        raise Http404(f"Invalid event id: {event_id_raw!r}")
                    event = get_object_or_404(GroupEvent, id=event_id, group=group)
                    event.name = request.POST.getlist("event_name[]")[index]
                    if event_time is not None:
                        event.event_time = event_time
                    event.instructions = request.POST.getlist("event_instructions[]")[
                        index
                    ]
                    event.venue_name = request.POST.getlist("event_venue_name[]")[index]
                    event.venue_address = request.POST.getlist("event_venue_address[]")[
                        index
                    ]
                    event.venue_map_link = request.POST.getlist("event_venue_map[]")[
                        index
                    ]
                    event.save()

            # Toolbox items: same sentinel scheme as events ("0"/"" = new).
            toolbox_ids = request.POST.getlist("toolbox_item_id[]")
            toolbox_titles = request.POST.getlist("toolbox_title[]")
            toolbox_links = request.POST.getlist("toolbox_link_url[]")
            toolbox_icons = request.POST.getlist("toolbox_icon[]")
            for index, raw_title in enumerate(toolbox_titles):
                title = (raw_title or "").strip()[:26]
                if not title:
                    continue
                link = (
                    toolbox_links[index] if index < len(toolbox_links) else ""
                ).strip()
                if "://" in link:
                    scheme = link.split("://", 1)[0].lower()
                    if scheme not in ("http", "https"):
                        raise SuspiciousOperation(f"Invalid toolbox link: {link!r}")
                elif link:
                    link = f"https://{link}"
                try:
                    _http_url_validator(link)
                except ValidationError:
                    raise SuspiciousOperation(f"Invalid toolbox link: {link!r}")
                if len(link) > 200:
                    raise SuspiciousOperation("Toolbox link is too long")
                icon = (
                    toolbox_icons[index] if index < len(toolbox_icons) else ""
                ).strip()
                if not ICON_CLASS_RE.match(icon):
                    icon = "fas fa-wrench"
                item_id_raw = toolbox_ids[index] if index < len(toolbox_ids) else ""
                if not item_id_raw or item_id_raw == "0":
                    ToolboxItem.objects.create(
                        group=group, title=title, link_url=link, icon=icon
                    )
                else:
                    try:
                        item_id = uuid.UUID(item_id_raw)
                    except ValueError:
                        raise Http404(f"Invalid toolbox item id: {item_id_raw!r}")
                    item = get_object_or_404(ToolboxItem, id=item_id, group=group)
                    item.title = title
                    item.link_url = link
                    item.icon = icon
                    item.save()

            return redirect("view_group", group.id)
        timezone.activate(_group_tz(group))
        return render(
            request,
            "edit_group.html",
            {
                "group": group,
                "group_members": group_members,
                "events": events,
                "toolbox_items": toolbox_items,
                "event_time_form": EventTimeForm(),
                "description_form": DescriptionForm(
                    initial={"description": group.description}
                ),
            },
        )
    return redirect("dashboard")


@login_required
def view_group(request, group_id):
    group = Group.objects.filter(id=group_id).first()
    group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if group_member:
        group_members = group.members.filter(is_deleted=False).all()
        events = (
            group.events.all()
            .order_by("event_time")
            .annotate(
                going_count=Count(
                    "rsvps", filter=Q(rsvps__status=GroupEventRSVP.Status.GOING)
                ),
                not_going_count=Count(
                    "rsvps", filter=Q(rsvps__status=GroupEventRSVP.Status.NOT_GOING)
                ),
                maybe_count=Count(
                    "rsvps", filter=Q(rsvps__status=GroupEventRSVP.Status.MAYBE)
                ),
                my_rsvp_display=Subquery(
                    GroupEventRSVP.objects.filter(
                        event=OuterRef("pk"), user=request.user
                    )
                    .annotate(
                        display=Case(
                            When(
                                status=GroupEventRSVP.Status.GOING,
                                then=Value("Going"),
                            ),
                            When(
                                status=GroupEventRSVP.Status.NOT_GOING,
                                then=Value("Not Going"),
                            ),
                            When(
                                status=GroupEventRSVP.Status.MAYBE,
                                then=Value("Maybe"),
                            ),
                            default=Value(""),
                            output_field=CharField(),
                        )
                    )
                    .values("display")[:1]
                ),
            )
        )
        timezone.activate(_group_tz(group))
        return render(
            request,
            "view_group.html",
            {
                "group": group,
                "is_admin": group_member.is_admin,
                "group_members": group_members,
                "events": events,
                "toolbox_items": group.toolbox_items.all(),
            },
        )
    return redirect("dashboard")


@login_required
def add_group_member(request, group_id):
    group = Group.objects.filter(id=group_id).first()
    current_group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if current_group_member and current_group_member.is_admin:
        invite_url = f"{request.scheme}://{request.get_host()}{group.get_invite_url()}"
        if request.method == "POST":
            user = User.objects.filter(username=request.POST["email"]).first()
            if user:
                new_group_member = GroupMember(
                    user=user, group=group, is_admin=request.POST.get("is_admin", False)
                )
                new_group_member.save()
                send_invitation_email(
                    group.name,
                    "kathleen@droverapp.org",
                    [request.POST["email"]],
                )
            else:
                send_invitation_email(
                    group.name,
                    "kathleen@droverapp.org",
                    [request.POST["email"]],
                    invite_url,
                )
            return redirect("view_group", group.id)
        return render(request, "add_member.html")
    return redirect("dashboard")


@login_required
def edit_group_member(request, group_id, member_id):
    group = Group.objects.filter(id=group_id).first()
    current_dr_group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if current_dr_group_member and current_dr_group_member.is_admin:
        member = GroupMember.objects.filter(
            group=group, id=member_id, is_deleted=False
        ).first()
        if member:
            if request.method == "POST":
                member.is_admin = request.POST.get("is_admin", None) == "on"
                member.save()
                return redirect("edit_group", group.id)
            return render(
                request, "edit_member.html", {"member": member, "group": group}
            )
    return redirect("dashboard")


@login_required
@require_http_methods(["POST"])
def remove_group_member(request, group_id, member_id):
    if request.method == "POST":
        group = Group.objects.filter(id=group_id).first()
        current_dr_group_member = GroupMember.objects.filter(
            group=group, user=request.user, is_deleted=False
        ).first()
        if current_dr_group_member and current_dr_group_member.is_admin:
            member = GroupMember.objects.filter(
                group=group, id=member_id, is_deleted=False
            ).first()
            if member:
                member.is_deleted = True
                member.save()
                return redirect("edit_group", group.id)
    return redirect("dashboard")


@login_required
def send_message(request, group_id):
    group = Group.objects.filter(id=group_id).first()
    current_dr_group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if current_dr_group_member:
        if request.method == "POST":
            message_type = "AM" if current_dr_group_member.is_admin else "MA"
            message = GroupMessage(
                message=request.POST["message"],
                sender=request.user,
                group=group,
                message_time=timezone.now(),
                message_type=message_type,
            )
            message.save()

            print(request.FILES)
            if request.FILES.get("message-image", ""):
                print("I am there")
                message_image = GroupMessageImage(
                    group_message=message, image=request.FILES["message-image"]
                )
                message_image.save()

            message_receivers = GroupMember.objects.filter(
                group=group, is_admin=message_type == "MA", is_deleted=False
            )
            message_url = "{}://{}{}".format(
                request.scheme,
                request.get_host(),
                generate_short_url(
                    reverse(
                        "conversation_details",
                        kwargs={
                            "group_id": group.id,
                            "message_id": message.id,
                        },
                    )
                ),
            )
            for receiver in message_receivers:
                send_text_message(
                    receiver.user.contact_number, request.POST["message"], message_url
                )
            return redirect("view_group", group.id)
        return render(
            request,
            "compose_message.html",
            {"is_admin": current_dr_group_member.is_admin},
        )
    return redirect("dashboard")


@login_required
def invite(request, group_id):
    group = Group.objects.filter(id=group_id).first()
    current_group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if group and not current_group_member:
        if request.method == "POST":
            new_group_member = GroupMember(
                user=request.user, group=group, is_admin=False
            )
            new_group_member.save()
            return redirect("view_group", group.id)
        return render(request, "group_invite.html", {"group_name": group.name})
    return redirect("dashboard")


@login_required
def inbox(request, group_id):
    group = Group.objects.filter(id=group_id).first()
    current_group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if current_group_member:
        if current_group_member.is_admin:
            sent_messages = (
                GroupMessage.objects.filter(group=group, message_type="AM")
                .all()
                .order_by("-message_time")
            )
            received_messages = (
                GroupMessage.objects.filter(group=group, message_type="MA")
                .all()
                .order_by("-message_time")
            )
        else:
            sent_messages = (
                GroupMessage.objects.filter(
                    group=group, message_type="MA", sender=request.user
                )
                .all()
                .order_by("-message_time")
            )
            received_messages = (
                GroupMessage.objects.filter(group=group, message_type="AM")
                .filter(Q(receiver=None) | Q(receiver=request.user))
                .all()
                .order_by("-message_time")
            )

        return render(
            request,
            "group_inbox.html",
            {
                "group": group,
                "sent_messages": sent_messages,
                "received_messages": received_messages,
            },
        )
    return redirect("dashboard")


@login_required
def conversations(request, group_id):
    group = Group.objects.filter(id=group_id).first()
    current_group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if current_group_member:
        if current_group_member.is_admin:
            sent_messages = (
                GroupMessage.objects.filter(
                    group=group, message_type="AM", reply_to__isnull=True
                )
                .all()
                .order_by("-message_time")
                .annotate(
                    conversation_count=Subquery(
                        GroupMessage.objects.filter(reply_to=OuterRef("id"))
                        .values("reply_to")
                        .annotate(count=Count("pk"))
                        .values("count")
                    )
                )
            )
            received_messages = (
                GroupMessage.objects.filter(
                    group=group, message_type="MA", reply_to__isnull=True
                )
                .all()
                .order_by("-message_time")
                .annotate(
                    conversation_count=Subquery(
                        GroupMessage.objects.filter(reply_to=OuterRef("id"))
                        .values("reply_to")
                        .annotate(count=Count("pk"))
                        .values("count")
                    )
                )
            )
        else:
            sent_messages = (
                GroupMessage.objects.filter(
                    group=group,
                    message_type="MA",
                    sender=request.user,
                    reply_to__isnull=True,
                )
                .all()
                .order_by("-message_time")
                .annotate(
                    conversation_count=Subquery(
                        GroupMessage.objects.filter(reply_to=OuterRef("id"))
                        .values("reply_to")
                        .annotate(count=Count("pk"))
                        .values("count")
                    )
                )
            )
            received_messages = (
                GroupMessage.objects.filter(
                    group=group, message_type="AM", reply_to__isnull=True
                )
                .filter(Q(receiver=None) | Q(receiver=request.user))
                .all()
                .order_by("-message_time")
                .annotate(
                    conversation_count=Subquery(
                        GroupMessage.objects.filter(reply_to=OuterRef("id"))
                        .values("reply_to")
                        .annotate(count=Count("pk"))
                        .values("count")
                    )
                )
            )

        return render(
            request,
            "group_conversation.html",
            {
                "group": group,
                "sent_messages": sent_messages,
                "received_messages": received_messages,
            },
        )
    return redirect("dashboard")


@login_required
def message_details(request, group_id, message_id):
    group = Group.objects.filter(id=group_id).first()
    current_group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if current_group_member:
        if request.method == "POST":
            message_type = "AM" if current_group_member.is_admin else "MA"
            receiver = User.objects.filter(
                username=request.POST["receiver_email"]
            ).first()
            message = GroupMessage(
                message=request.POST["reply"],
                sender=request.user,
                receiver=receiver,
                reply_to_id=message_id,
                group=group,
                message_time=timezone.now(),
                message_type=message_type,
            )
            message.save()

            message_url = "{}://{}{}".format(
                request.scheme,
                request.get_host(),
                generate_short_url(
                    reverse(
                        "message_details",
                        kwargs={
                            "group_id": group.id,
                            "message_id": message.id,
                        },
                    )
                ),
            )
            send_text_message(
                receiver.contact_number, request.POST["reply"], message_url
            )
            return redirect("view_group", group.id)
        if current_group_member.is_admin:
            message = GroupMessage.objects.filter(group=group, id=message_id).first()
        else:
            message = GroupMessage.objects.filter(group=group, id=message_id).first()

        return render(
            request, "message_details.html", {"group": group, "message": message}
        )
    return redirect("dashboard")


@login_required
def conversation_details(request, group_id, message_id):
    group = Group.objects.filter(id=group_id).first()
    current_group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if current_group_member:
        if request.method == "POST":
            message_type = "AM" if current_group_member.is_admin else "MA"
            receiver = User.objects.filter(
                username=request.POST["receiver_email"]
            ).first()
            message = GroupMessage(
                message=request.POST["reply"],
                sender=request.user,
                receiver=receiver,
                reply_to_id=message_id,
                group=group,
                message_time=timezone.now(),
                message_type=message_type,
            )
            message.save()

            message_url = "{}://{}{}".format(
                request.scheme,
                request.get_host(),
                generate_short_url(
                    reverse(
                        "conversation_details",
                        kwargs={
                            "group_id": group.id,
                            "message_id": message.id,
                        },
                    )
                ),
            )
            send_text_message(
                receiver.contact_number, request.POST["reply"], message_url
            )
            return redirect("conversation_details", group_id, message_id)
        message = GroupMessage.objects.filter(group=group, id=message_id).first()
        conversations = (
            GroupMessage.objects.filter(group=group, reply_to_id=message_id)
            .filter(Q(sender=request.user) | Q(receiver=request.user))
            .all()
        )

        sender = message.sender
        if sender == request.user:
            for conversation in conversations:
                if (
                    conversation.sender != request.user
                    and message.message_type != conversation.message_type
                ):
                    sender = conversation.sender
                    break

        return render(
            request,
            "conversation_details.html",
            {
                "group": group,
                "message": message,
                "conversations": conversations,
                "sender": sender,
            },
        )
    return redirect("dashboard")


@login_required
def rsvp_event(request, group_id, event_id):
    status = (
        request.POST.get("status")
        if request.method == "POST"
        else request.GET.get("status")
    )
    if status:
        status = status.upper()

    group = Group.objects.filter(id=group_id).first()
    if not group:
        return redirect("dashboard")

    event = GroupEvent.objects.filter(id=event_id, group=group).first()
    if not event:
        return redirect("view_group", group_id=group_id)

    group_member = GroupMember.objects.filter(
        group=group, user=request.user, is_deleted=False
    ).first()
    if not group_member:
        return HttpResponseForbidden()

    if request.method == "POST":
        if status not in GroupEventRSVP.Status.values:
            return redirect("view_group", group_id=group_id)

        rsvp, created = GroupEventRSVP.objects.get_or_create(
            event=event, user=request.user, defaults={"status": status}
        )
        if not created and rsvp.status != status:
            rsvp.status = status
            rsvp.save(update_fields=["status", "updated_at"])

    return redirect("view_group", group_id=group_id)
