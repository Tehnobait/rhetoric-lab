"""Проверка ролей для страниц кабинетов."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.urls import reverse

TEACHER_ROLES = ("teacher", "admin")


# Возвращает код роли пользователя или None
def role_code(user):
    role = getattr(user, "role", None)
    return role.code if role else None


# Преподаватель – роль teacher/admin или суперпользователь
def is_teacher(user):
    return user.is_superuser or role_code(user) in TEACHER_ROLES


# Пускает на страницу только пользователей с указанными ролями
def role_required(*codes):
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if role_code(request.user) in codes:
                return view(request, *args, **kwargs)
            raise PermissionDenied

        return login_required(wrapper)

    return decorator


# Пускает преподавателя, администратора или суперпользователя
def teacher_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if is_teacher(request.user):
            return view(request, *args, **kwargs)
        raise PermissionDenied

    return login_required(wrapper)


# Адрес кабинета по роли; None – кабинета у пользователя нет
def cabinet_url(user):
    if not user.is_authenticated:
        return None
    if is_teacher(user):
        return reverse("teacher:overview")
    if role_code(user) == "student":
        return reverse("student:overview")
    return None
