from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from practice.permissions import is_teacher
from .forms import QuizForm
from .models import Lecture, Quiz, QuizAttempt, Topic
from .services import attempts_left, grade_attempt


# Список опубликованных тем со счётчиками опубликованных лекций и тестов
def topic_list(request):
    topics = Topic.objects.filter(is_published=True).annotate(
        lecture_count=Count(
            "lectures",
            filter=Q(lectures__is_published=True),
            distinct=True,
        ),
        quiz_count=Count(
            "quizzes",
            filter=Q(quizzes__is_published=True),
            distinct=True,
        ),
    )
    return render(request, "course/topic_list.html", {"topics": topics})


# Страница темы со списком опубликованных лекций и тестов
def topic_detail(request, slug):
    topic = get_object_or_404(Topic, slug=slug, is_published=True)
    context = {
        "topic": topic,
        "lectures": topic.lectures.filter(is_published=True),
        "quizzes": topic.quizzes.filter(is_published=True),
    }
    return render(request, "course/topic_detail.html", context)


# Страница лекции с навигацией к предыдущей и следующей лекции темы
def lecture_detail(request, topic_slug, slug):
    lecture = get_object_or_404(
        Lecture.objects.select_related("topic"),
        topic__slug=topic_slug,
        topic__is_published=True,
        slug=slug,
        is_published=True,
    )
    siblings = list(lecture.topic.lectures.filter(is_published=True))
    index = siblings.index(lecture)
    context = {
        "lecture": lecture,
        "prev_lecture": siblings[index - 1] if index > 0 else None,
        "next_lecture": (
            siblings[index + 1] if index < len(siblings) - 1 else None
        ),
    }
    return render(request, "course/lecture_detail.html", context)


# Прохождение теста с проверкой остатка попыток и валидацией ответов
@login_required
def quiz_detail(request, pk):
    quiz = get_object_or_404(
        Quiz.objects.select_related("topic"),
        pk=pk,
        is_published=True,
        topic__is_published=True,
    )
    left = attempts_left(request.user, quiz)
    has_questions = quiz.questions.exists()
    form = None
    if left != 0 and has_questions:
        form = QuizForm(request.POST or None, quiz=quiz)
        if request.method == "POST":
            if form.is_valid():
                attempt = grade_attempt(
                    request.user, quiz, form.get_answers()
                )
                messages.success(request, "Тест проверен.")
                return redirect("quiz_result", pk=attempt.pk)
            messages.error(request, "Ответьте на все вопросы.")
    elif request.method == "POST":
        messages.warning(request, "Попытки по этому тесту закончились.")
    context = {
        "quiz": quiz,
        "form": form,
        "attempts_left": left,
        "has_questions": has_questions,
        "history": quiz.attempts.filter(user=request.user),
    }
    return render(request, "course/quiz_detail.html", context)


# Просмотр результата попытки только владельцем или сотрудником
@login_required
def quiz_result(request, pk):
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related("quiz__topic", "user"), pk=pk
    )
    if attempt.user != request.user and not is_teacher(request.user):
        raise PermissionDenied
    answers = (
        attempt.answers.select_related("question")
        .prefetch_related("choices")
        .order_by("question__position", "question__pk")
    )
    context = {"attempt": attempt, "answers": answers}
    return render(request, "course/quiz_result.html", context)
