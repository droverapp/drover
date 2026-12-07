from django import forms
from django.contrib import admin

from .models import Group, GroupEvent, GroupMember, ToolboxItem
from .widgets import IconPickerInput


class ToolboxItemAdminForm(forms.ModelForm):
    class Meta:
        model = ToolboxItem
        fields = "__all__"
        widgets = {
            "icon": IconPickerInput(attrs={"class": "iconpicker vTextField"}),
        }


@admin.register(ToolboxItem)
class ToolboxItemAdmin(admin.ModelAdmin):
    form = ToolboxItemAdminForm
    list_display = ("title", "group", "link_url", "icon")
    list_filter = ("group",)
    search_fields = ("title", "link_url")
    autocomplete_fields = ("group",)


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    search_fields = ("name",)


admin.site.register(GroupMember)
admin.site.register(GroupEvent)
