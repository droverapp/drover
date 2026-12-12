import bleach
from prose.fields import RichTextField

DESCRIPTION_ALLOWED_TAGS = ["p", "strong", "i", "u", "b", "em", "a"]


class GroupDescriptionField(RichTextField):
    """Rich text field that keeps the project's original bleach allowlist."""

    def pre_save(self, model_instance, add):
        raw_html = getattr(model_instance, self.attname)
        if not raw_html:
            return raw_html
        return bleach.clean(raw_html, tags=DESCRIPTION_ALLOWED_TAGS)
