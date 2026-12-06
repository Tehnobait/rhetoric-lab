from django.test import TestCase
from django.urls import reverse

from .models import User


# Проверка присвоения роли студента при самостоятельной регистрации
class RegistrationTests(TestCase):
    def test_register_assigns_student_role(self):
        response = self.client.post(reverse("register"), {
            "username": "student_test",
            "last_name": "Иванов",
            "first_name": "Иван",
            "email": "ivanov@example.com",
            "password1": "Rhetoric-2026!",
            "password2": "Rhetoric-2026!",
        })
        self.assertRedirects(
            response, reverse("cabinet"), fetch_redirect_response=False
        )
        user = User.objects.get(username="student_test")
        self.assertEqual(user.role.code, "student")
