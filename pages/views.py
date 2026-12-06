"""Публичные страницы: открываются без входа в систему."""
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import User
from .forms import FeedbackForm
from .models import FaqItem, News, Term


# Главная страница: краткое описание курса и три последних объявления
def home(request):
    news = News.objects.filter(is_published=True)[:3]
    return render(request, "pages/home.html", {"news": news})


# Страница описания учебного курса
def about(request):
    return render(request, "pages/about.html")


# Словарь терминов с поиском по части слова
def glossary(request):
    query = request.GET.get("q", "").strip()
    terms = Term.objects.all()
    if query:
        terms = terms.filter(word__icontains=query)
    context = {"terms": terms, "query": query}
    return render(request, "pages/glossary.html", context)


# Список опубликованных объявлений с постраничным выводом
def news_list(request):
    news = News.objects.filter(is_published=True)
    page = Paginator(news, 10).get_page(request.GET.get("page"))
    return render(request, "pages/news_list.html", {"page": page})


# Страница отдельного объявления
def news_detail(request, pk):
    item = get_object_or_404(News, pk=pk, is_published=True)
    return render(request, "pages/news_detail.html", {"item": item})


# Раздел часто задаваемых вопросов
def faq(request):
    items = FaqItem.objects.all()
    return render(request, "pages/faq.html", {"items": items})


# Список активных преподавателей кафедры
def teachers(request):
    people = User.objects.filter(
        role__code="teacher", is_active=True
    ).order_by("last_name", "first_name")
    return render(request, "pages/teachers.html", {"people": people})


# Страница тренажёра темпа речи
def trainer(request):
    return render(request, "pages/trainer.html")


# Контакты и обработка формы обратной связи
def contacts(request):
    form = FeedbackForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Спасибо! Сообщение отправлено.")
            return redirect("contacts")
        messages.error(request, "Сообщение не отправлено: проверьте поля.")
    return render(request, "pages/contacts.html", {"form": form})
