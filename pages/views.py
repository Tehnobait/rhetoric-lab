from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import Role, User
from course.models import Lecture, Quiz, Topic
from practice.permissions import cabinet_url
from practice.services import tempo_texts
from .forms import FeedbackForm
from .models import FaqItem, News, Term


# Главная: витрина курса, разделы, цифры и последние объявления
def home(request):
    return render(
        request,
        "pages/home.html",
        {
            "published_news": News.objects.filter(is_published=True)[:3],
            "topics_count": Topic.objects.filter(is_published=True).count(),
            "lectures_count": Lecture.objects.filter(
                is_published=True, topic__is_published=True
            ).count(),
            "quizzes_count": Quiz.objects.filter(
                is_published=True, topic__is_published=True
            ).count(),
            "terms_count": Term.objects.count(),
            "cabinet_url": cabinet_url(request.user),
        },
    )


# Страница «О курсе»
def about(request):
    return render(request, "pages/about.html")


# Публичный тренажёр темпа: без входа и без переноса в форму сдачи
def trainer(request):
    texts = tempo_texts()
    selected = request.GET.get("a", "")
    current = (
        texts.filter(pk=int(selected)).first()
        if selected.isdigit()
        else None
    )
    if current is None:
        current = texts.first()
    return render(
        request,
        "pages/trainer.html",
        {"texts": texts, "current": current},
    )


# Словарь риторических терминов с поиском
def glossary(request):
    query = request.GET.get("q", "").strip()
    terms = Term.objects.all()
    if query:
        terms = terms.filter(
            Q(word__icontains=query) | Q(definition__icontains=query)
        )
    return render(
        request, "pages/glossary.html", {"terms": terms, "query": query}
    )


# Лента объявлений курса
def news_list(request):
    paginator = Paginator(News.objects.filter(is_published=True), 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "pages/news_list.html", {"page": page_obj})


# Карточка отдельного объявления
def news_detail(request, pk):
    item = get_object_or_404(News, pk=pk, is_published=True)
    return render(request, "pages/news_detail.html", {"item": item})


# Часто задаваемые вопросы
def faq(request):
    items = FaqItem.objects.all()
    return render(request, "pages/faq.html", {"items": items})


# Преподаватели курса
def teachers(request):
    people = User.objects.filter(
        role__code=Role.TEACHER, is_active=True
    ).order_by("last_name", "first_name", "username")
    return render(request, "pages/teachers.html", {"people": people})


# Форма обратной связи
def contacts(request):
    form = FeedbackForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Сообщение отправлено.")
            return redirect("contacts")
        messages.error(request, "Проверьте поля формы.")
    return render(request, "pages/contacts.html", {"form": form})
