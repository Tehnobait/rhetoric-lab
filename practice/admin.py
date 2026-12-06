from django.contrib import admin

from .models import Assignment, Criterion, Score, Status, Submission, TaskType

# Временная регистрация практических заданий, критериев и работ
admin.site.register([TaskType, Criterion, Assignment, Status, Submission, Score])
