from django.apps import AppConfig


# Конфигурация приложения course
class CourseConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "course"
    verbose_name = "Темы и лекции"
