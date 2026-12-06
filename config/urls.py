from django.contrib import admin
from django.urls import path

admin.site.site_header = "Учебное приложение по риторике"
admin.site.site_title = "Риторика"
admin.site.index_title = "Администрирование"

urlpatterns = [
    path("admin/", admin.site.urls),
]
