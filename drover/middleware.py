from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.utils import timezone


def _zoneinfo(name):
    if not name:
        return None
    try:
        return ZoneInfo(name)
    except (OSError, ZoneInfoNotFoundError, ValueError):
        return None


class TimezoneMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        tz = _zoneinfo(request.COOKIES.get("django_timezone", ""))
        user = getattr(request, "user", None)
        authenticated = user is not None and user.is_authenticated
        if tz is None and authenticated:
            tz = _zoneinfo(getattr(user, "timezone", ""))
        if tz is not None:
            timezone.activate(tz)
            if authenticated and getattr(user, "timezone", None) != str(tz):
                user.timezone = str(tz)
                user.save(update_fields=["timezone"])
        else:
            timezone.activate(ZoneInfo(settings.TIME_ZONE))
        try:
            return self.get_response(request)
        finally:
            timezone.deactivate()
