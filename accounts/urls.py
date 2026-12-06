from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.RhetoricLoginView.as_view(), name="login"),
    path("logout/", views.RhetoricLogoutView.as_view(), name="logout"),
    path("register/", views.register, name="register"),
]
