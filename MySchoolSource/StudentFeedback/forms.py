from django import forms
from django.forms import ModelForm
from StudentFeedback import models
from StudentFeedback.models import FeedbackFormQuestion


class FormFeedback(ModelForm):
    CHOICES = [(1, ''),
               (2, ''),
               (3, ''),
               (4, ''),
               (5, '')]
    feedback_rating = forms.ChoiceField(choices=CHOICES, widget=forms.RadioSelect(), label=False, label_suffix=False)

    class Meta:
        model = models.Feedback
        fields = ['feedback_form_question', 'feedback_rating', 'feedback_comments']
        widgets = {'feedback_comments': forms.Textarea(attrs={'cols': 80, 'rows': 5})}
