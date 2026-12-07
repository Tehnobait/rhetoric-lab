from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

DEMO_PASS = "Demo-Rhetoric-2026"


# Тесты команды создания трёх демонстрационных учётных записей
class CreateDemoUsersTests(TestCase):
    def run_command(self, **kwargs):
        call_command("create_demo_users", stdout=StringIO(), **kwargs)

    def test_creates_users_with_roles(self):
        self.run_command(password=DEMO_PASS)
        users = get_user_model().objects
        self.assertEqual(users.get(username="admin").role.code, "admin")
        self.assertEqual(users.get(username="teacher1").role.code, "teacher")
        student = users.get(username="student1")
        self.assertEqual(student.role.code, "student")
        self.assertIsNotNone(student.group)
        self.assertTrue(student.check_password(DEMO_PASS))

    def test_second_run_updates(self):
        self.run_command(password=DEMO_PASS)
        self.run_command(password=DEMO_PASS)
        names = ["admin", "teacher1", "student1"]
        count = get_user_model().objects.filter(username__in=names).count()
        self.assertEqual(count, 3)

    def test_password_required(self):
        with mock.patch.dict("os.environ", {"DEMO_PASSWORD": ""}):
            with self.assertRaises(CommandError):
                self.run_command()
