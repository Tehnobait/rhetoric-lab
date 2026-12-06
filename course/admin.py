from django.contrib import admin

from .models import Lesson, Topic

# Временная регистрация тем и лекций курса
admin.site.register([Topic, Lesson])
