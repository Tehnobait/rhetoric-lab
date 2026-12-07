"""Маршруты кабинета студента."""
from django.urls import path

from . import student_views as views

app_name = "student"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("assignments/<int:pk>/", views.assignment_detail, name="assignment"),
    path("trainer/", views.trainer, name="trainer"),
    path("quizzes/", views.quiz_results, name="quiz_results"),
    path("grades/", views.grades, name="grades"),
    path("files/<int:pk>/", views.submission_file, name="file"),
    path("report/", views.report, name="report"),
]
