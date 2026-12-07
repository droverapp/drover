from django import forms
from django.utils.html import conditional_escape, format_html


class IconPickerInput(forms.TextInput):
    """Text input enhanced with fontawesome-iconpicker.

    Renders an input group: the text input (which stores the icon class
    string, e.g. "fas fa-wrench") plus a clickable <i> preview. The
    iconpicker JS keeps the input value and the preview in sync.
    """

    class Media:
        css = {
            "all": (
                "vendor/font-awesome/css/all.min.css",
                "vendor/fontawesome-iconpicker/fontawesome-iconpicker.min.css",
                "groups/css/iconpicker-admin.css",
            )
        }
        js = (
            "groups/js/iconpicker_shim.js",
            "vendor/fontawesome-iconpicker/fontawesome-iconpicker.min.js",
            "groups/js/iconpicker_init.js",
        )

    def render(self, name, value, attrs=None, renderer=None):
        attrs = dict(attrs or {})
        classes = attrs.get("class", "").split()
        if "iconpicker" not in classes:
            classes.append("iconpicker")
        attrs["class"] = " ".join(classes)
        input_html = super().render(name, value, attrs, renderer=renderer)
        icon_class = conditional_escape(value or "fas fa-wrench")
        return format_html(
            '<div class="input-group iconpicker-container">'
            "{}"
            '<span class="input-group-addon iconpicker-component">'
            '<i class="{}"></i></span>'
            "</div>",
            input_html,
            icon_class,
        )
