from django.urls import path

from . import views

# Маршруты с фиксированным префиксом стоят выше маршрутов со slug
urlpatterns = [
    path("", views.topic_list, name="topic_list"),
    path("quiz/<int:pk>/", views.quiz_detail, name="quiz_detail"),
    path("attempt/<int:pk>/", views.quiz_result, name="quiz_result"),
    path("<slug:slug>/", views.topic_detail, name="topic_detail"),
    path(
        "<slug:topic_slug>/<slug:slug>/",
        views.lecture_detail,
        name="lecture_detail",
    ),
]
