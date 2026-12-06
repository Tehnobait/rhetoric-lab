from django.db import migrations

STATUSES = [
    ("submitted", "На проверке"),
    ("returned", "На доработке"),
    ("accepted", "Зачтено"),
]


# Заполнение справочника начальных статусов проверки работ
def add_statuses(apps, schema_editor):
    Status = apps.get_model("practice", "Status")
    for code, name in STATUSES:
        Status.objects.get_or_create(code=code, defaults={"name": name})


class Migration(migrations.Migration):
    dependencies = [("practice", "0001_initial")]
    operations = [
        migrations.RunPython(add_statuses, migrations.RunPython.noop),
    ]
