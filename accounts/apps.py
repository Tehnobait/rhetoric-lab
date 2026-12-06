from django.apps import AppConfig


# Конфигурация приложения accounts
class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Пользователи и роли"
