from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render

from .forms import LoginForm, StudentRegistrationForm


# Вход пользователя в систему с приветственным уведомлением
class RhetoricLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.request.user
        name = user.get_full_name() or user.username
        messages.success(self.request, f"Добро пожаловать, {name}!")
        return response


# Выход пользователя из системы с информационным уведомлением
class RhetoricLogoutView(LogoutView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, "Вы вышли из системы.")
        return response


# Самостоятельная регистрация студента
def register(request):
    if request.user.is_authenticated:
        return redirect("cabinet")
    form = StudentRegistrationForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Регистрация прошла успешно.")
            return redirect("cabinet")
        messages.error(request, "Проверьте поля формы.")
    return render(request, "accounts/register.html", {"form": form})


# Перенаправление в личный кабинет или панель администратора по роли
@login_required
def cabinet(request):
    role = getattr(request.user.role, "code", None)
    if request.user.is_superuser or role == "admin":
        return redirect("admin:index")
    if role == "student":
        return redirect("student:overview")
    return render(request, "accounts/cabinet.html", {"role": role})
