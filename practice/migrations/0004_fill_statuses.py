"""Заполняет справочник статусов работ."""
from django.db import migrations

STATUSES = [
    ("none", "Ответ не представлен", 0),
    ("review", "На проверке", 1),
    ("rework", "На доработке", 2),
    ("accepted", "Зачтено", 3),
]


# Создаёт четыре статуса или обновляет их подписи
def add_statuses(apps, schema_editor):
    Status = apps.get_model("practice", "Status")
    Status.objects.all().delete()
    for code, title, position in STATUSES:
        Status.objects.update_or_create(
            code=code, defaults={"title": title, "position": position},
        )


# Откат: удаляет статусы, созданные этой миграцией
def remove_statuses(apps, schema_editor):
    Status = apps.get_model("practice", "Status")
    Status.objects.filter(code__in=[s[0] for s in STATUSES]).delete()


class Migration(migrations.Migration):
    dependencies = [
        (
            "practice",
            "0003_alter_assignment_options_alter_criterion_options_and_more",
        ),
    ]
    operations = [
        migrations.RunPython(add_statuses, remove_statuses),
    ]
