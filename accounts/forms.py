from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Role, User


# Примесь для автоматического добавления классов оформления Bootstrap полям формы
class BootstrapMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control"


# Форма входа в систему
class LoginForm(BootstrapMixin, AuthenticationForm):
    pass


# Форма самостоятельной регистрации студента
class StudentRegistrationForm(BootstrapMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "last_name", "first_name", "email", "group")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # ФИО и почта обязательны для формирования учебных ведомостей
        for name in ("last_name", "first_name", "email"):
            self.fields[name].required = True

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = Role.objects.get(code="student")
        if commit:
            user.save()
        return user
