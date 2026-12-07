"""Маршруты кабинета преподавателя."""
from django.urls import path

from . import teacher_views as views

app_name = "teacher"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("queue/", views.queue, name="queue"),
    path("review/<int:pk>/", views.review, name="review"),
    path("gradebook/", views.gradebook, name="gradebook"),
    path(
        "gradebook/<int:group_pk>/xlsx/",
        views.gradebook_xlsx,
        name="gradebook_xlsx",
    ),
    path("students/<int:pk>/", views.student_card, name="student"),
    path(
        "students/<int:pk>/report/",
        views.student_report,
        name="student_report",
    ),
    path("quizzes/", views.quiz_summary, name="quiz_summary"),
    path("quizzes/<int:pk>/", views.quiz_questions, name="quiz_questions"),
]
