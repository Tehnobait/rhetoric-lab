from django.apps import AppConfig


# Конфигурация приложения pages
class PagesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "pages"
    verbose_name = "Содержимое сайта"
