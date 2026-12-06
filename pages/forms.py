from django import forms

from accounts.forms import BootstrapMixin
from .models import Feedback


# Форма обратной связи на странице контактов
class FeedbackForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ("name", "email", "subject", "message")
        widgets = {"message": forms.Textarea(attrs={"rows": 5})}
