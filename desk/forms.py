from django import forms
from .models import Ticket, Note

class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["title", "description"]

class StatusForm(forms.Form):
    status = forms.ChoiceField(choices=Ticket.Status.choices)

class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ["body"]
