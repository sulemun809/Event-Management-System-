from django import forms
from datetime import date, time
from .models import Event, Venue, EventChangeRequest


class EventProposalForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["event_name", "description", "start_date", "end_date", "start_time", "end_time", "expected_number_attendees", "venue"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["venue"].queryset = Venue.objects.filter(is_active=True)

    def clean(self):
        cleaned = super().clean()
        start_date, end_date = cleaned.get("start_date"), cleaned.get("end_date")
        start_time, end_time = cleaned.get("start_time"), cleaned.get("end_time")
        attendees, venue = cleaned.get("expected_number_attendees"), cleaned.get("venue")
        if start_date and end_date and end_date < start_date:
            self.add_error("end_date", "End date cannot be before the start date.")
        if start_date and end_date and start_date == end_date and start_time and end_time and end_time <= start_time:
            self.add_error("end_time", "For a single-day event, the end time must be later than the start time.")
        if attendees is not None and venue and attendees > venue.capacity:
            self.add_error("expected_number_attendees", f"This venue can hold at most {venue.capacity} people.")
        return cleaned


class MinuteSheetForm(forms.Form):
    facilities_requested = forms.CharField(widget=forms.Textarea(attrs={"rows": 4}))
    budget_requested = forms.DecimalField(min_value=0, max_digits=12, decimal_places=2, initial=0)
    justification = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))


class DecisionForm(forms.Form):
    decision_note = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}), label="Decision note")


class EventChangeRequestForm(forms.ModelForm):
    class Meta:
        model = EventChangeRequest
        fields = ["field_name", "proposed_value", "reason"]
        widgets = {"proposed_value": forms.Textarea(attrs={"rows": 2}), "reason": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["proposed_value"].help_text = (
            "Dates: YYYY-MM-DD; times: HH:MM; expected attendees: a positive whole number; "
            "venue: enter an active Venue ID from the admin panel."
        )

    def clean_proposed_value(self):
        value = self.cleaned_data["proposed_value"].strip()
        field = self.cleaned_data.get("field_name")
        if field in (EventChangeRequest.Field.START_DATE, EventChangeRequest.Field.END_DATE):
            try:
                date.fromisoformat(value)
            except ValueError:
                raise forms.ValidationError("Enter the date in YYYY-MM-DD format.")
        elif field in (EventChangeRequest.Field.START_TIME, EventChangeRequest.Field.END_TIME):
            try:
                time.fromisoformat(value)
            except ValueError:
                raise forms.ValidationError("Enter the time in HH:MM format.")
        elif field == EventChangeRequest.Field.ATTENDEES:
            try:
                if int(value) <= 0:
                    raise ValueError
            except ValueError:
                raise forms.ValidationError("Enter a positive whole number.")
        elif field == EventChangeRequest.Field.VENUE:
            if not value.isdigit() or not Venue.objects.filter(pk=int(value), is_active=True).exists():
                raise forms.ValidationError("Enter the ID of an existing active venue.")
        elif not value:
            raise forms.ValidationError("This value cannot be empty.")
        elif field == EventChangeRequest.Field.EVENT_NAME and len(value) > 100:
            raise forms.ValidationError("Event names must be 100 characters or fewer.")
        return value

