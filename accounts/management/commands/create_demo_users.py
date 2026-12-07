import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import Role, StudyGroup

DEMO_GROUP = "ДЕМО-1"
ROLE_NAMES = {
    "admin": "Администратор",
    "teacher": "Преподаватель",
    "student": "Студент",
}
DEMO_USERS = [
    {
        "username": "admin",
        "role": "admin",
        "first_name": "Администратор",
        "last_name": "Курса",
        "is_staff": True,
        "is_superuser": True,
    },
    {
        "username": "teacher1",
        "role": "teacher",
        "first_name": "Ирина",
        "last_name": "Соколова",
        "is_staff": False,
        "is_superuser": False,
    },
    {
        "username": "student1",
        "role": "student",
        "first_name": "Дмитрий",
        "last_name": "Орлов",
        "is_staff": False,
        "is_superuser": False,
    },
]


# Создаёт или обновляет трёх демо-пользователей (admin, teacher1, student1)
class Command(BaseCommand):
    help = "Создаёт или обновляет демо-пользователей admin, teacher1, student1"

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="",
            help="Общий пароль. Если не задан, берётся из DEMO_PASSWORD",
        )

    def handle(self, *args, **options):
        password = options["password"] or os.environ.get("DEMO_PASSWORD", "")
        if not password:
            raise CommandError(
                "Укажите пароль: --password или переменная DEMO_PASSWORD"
            )
        try:
            validate_password(password)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages))

        user_model = get_user_model()
        with transaction.atomic():
            group, _ = StudyGroup.objects.get_or_create(
                name=DEMO_GROUP,
                defaults={"year": timezone.now().year},
            )
            for data in DEMO_USERS:
                role, _ = Role.objects.get_or_create(
                    code=data["role"],
                    defaults={"name": ROLE_NAMES[data["role"]]},
                )
                user, created = user_model.objects.get_or_create(
                    username=data["username"],
                )
                user.first_name = data["first_name"]
                user.last_name = data["last_name"]
                user.is_staff = data["is_staff"]
                user.is_superuser = data["is_superuser"]
                user.role = role
                user.group = group if data["role"] == "student" else None
                user.set_password(password)
                user.save()
                status = "создан" if created else "обновлён"
                self.stdout.write(f"{user.username} ({role.code}) – {status}")
        self.stdout.write(self.style.SUCCESS("Демо-пользователи готовы"))
