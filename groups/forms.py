from django import forms
from django_flatpickr.schemas import FlatpickrOptions
from django_flatpickr.widgets import DateTimePickerInput
from prose.widgets import RichTextEditor


class EventTimeForm(forms.Form):
    event_time = forms.DateTimeField(
        required=False,
        widget=DateTimePickerInput(
            attrs={
                "class": "form-control",
                "id": "event_time",
                "placeholder": "Event Date and Time",
            },
            options=FlatpickrOptions(altFormat="m/d/Y h:i K"),
        ),
    )


class DescriptionForm(forms.Form):
    description = forms.CharField(
        required=False,
        widget=RichTextEditor(attrs={"id": "id_description"}),
    )
