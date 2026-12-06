from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin

from .exports import xlsx_response
from .models import Role, StudyGroup, User

STUDY_FIELDS = ("Учебные данные", {"fields": ("patronymic", "role", "group")})


# Настройка раздела пользователей с массовыми действиями и выгрузкой в Excel
@admin.register(User)
class RhetoricUserAdmin(UserAdmin):
    list_display = (
        "username", "last_name", "first_name",
        "role", "group", "is_active",
    )
    list_filter = ("role", "group", "is_active", "is_staff")
    search_fields = ("username", "last_name", "first_name", "email")
    fieldsets = UserAdmin.fieldsets + (STUDY_FIELDS,)
    add_fieldsets = UserAdmin.add_fieldsets + (STUDY_FIELDS,)
    actions = (
        "block_users", "unblock_users", "make_students", "export_xlsx",
    )

    @admin.action(description="Заблокировать выбранных пользователей")
    def block_users(self, request, queryset):
        # Исключаем текущего администратора, чтобы не заблокировать самого себя
        count = queryset.exclude(pk=request.user.pk).update(is_active=False)
        self.message_user(
            request, f"Заблокировано: {count}.", messages.WARNING
        )

    @admin.action(description="Разблокировать выбранных пользователей")
    def unblock_users(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f"Разблокировано: {count}.")

    @admin.action(description="Назначить роль «Студент»")
    def make_students(self, request, queryset):
        role = Role.objects.get(code="student")
        count = queryset.exclude(is_superuser=True).update(role=role)
        self.message_user(request, f"Роль «Студент» назначена: {count}.")

    @admin.action(description="Выгрузить выбранных в Excel")
    def export_xlsx(self, request, queryset):
        rows = [
            (
                user.username, user.last_name, user.first_name,
                user.email, str(user.role or ""),
                str(user.group or ""),
                "да" if user.is_active else "нет",
            )
            for user in queryset.select_related("role", "group")
        ]
        headers = (
            "Логин", "Фамилия", "Имя", "E-mail",
            "Роль", "Группа", "Активен",
        )
        return xlsx_response("users.xlsx", headers, rows)


# Справочник ролей системы
@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("code", "name")


# Справочник учебных групп
@admin.register(StudyGroup)
class StudyGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "year")
    search_fields = ("name",)
