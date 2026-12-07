from django.contrib import admin
from django.urls import include, path

from accounts import views as accounts_views

admin.site.site_header = "Учебное приложение по риторике"
admin.site.site_title = "Риторика"
admin.site.index_title = "Администрирование"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("cabinet/", include("practice.urls_student")),
    path("teacher/", include("practice.urls_teacher")),
    path("cabinet-role/", accounts_views.cabinet, name="cabinet"),
    path("topics/", include("course.urls")),
    path("", include("pages.urls")),
]
