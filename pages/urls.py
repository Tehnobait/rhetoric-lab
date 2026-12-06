from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("glossary/", views.glossary, name="glossary"),
    path("news/", views.news_list, name="news_list"),
    path("news/<int:pk>/", views.news_detail, name="news_detail"),
    path("faq/", views.faq, name="faq"),
    path("trainer/", views.trainer, name="trainer"),
    path("teachers/", views.teachers, name="teachers"),
    path("contacts/", views.contacts, name="contacts"),
]
