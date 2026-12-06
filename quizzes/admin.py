from django.contrib import admin

from .models import Answer, Attempt, Option, Question, Quiz

# Временная регистрация тестов, вопросов и попыток
admin.site.register([Quiz, Question, Option, Attempt, Answer])
