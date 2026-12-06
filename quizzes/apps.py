from django.apps import AppConfig


# Конфигурация приложения quizzes
class QuizzesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "quizzes"
    verbose_name = "Тесты"
