"""Страницы кабинета преподавателя."""
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from accounts.exports import xlsx_response
from accounts.models import StudyGroup
from course.models import Quiz
from .exports import docx_response, student_report_document
from .forms import ReviewForm
from .models import Status, Submission
from .permissions import teacher_required
from .services import (
    assignment_rows,
    best_quiz_results,
    full_name,
    gradebook_table,
    gradebook_xlsx_rows,
    question_stats,
    quiz_summary_rows,
    review_submission,
)

User = get_user_model()


# Группы для фильтра и выбранная группа из ?group=
def _group_choice(request, default_first=False):
    groups = StudyGroup.objects.all()
    value = request.GET.get("group", "")
    group = groups.filter(pk=int(value)).first() if value.isdigit() else None
    if group is None and default_first:
        group = groups.first()
    return groups, group


# Обзор: счётчики статусов, старые работы в очереди, группы
@teacher_required
def overview(request):
    counts = dict(
        Submission.objects.order_by()
        .values_list("status__code")
        .annotate(n=Count("id"))
    )
    summary = [
        (status, counts.get(status.code, 0))
        for status in Status.objects.exclude(code=Status.NOT_SUBMITTED)
    ]
    queue = (
        Submission.objects.filter(status__code=Status.ON_REVIEW)
        .select_related("student", "student__group", "assignment")
        .order_by("submitted_at")[:5]
    )
    student_counts = dict(
        User.objects.filter(role__code="student")
        .order_by()
        .values_list("group")
        .annotate(n=Count("id"))
    )
    groups = [
        (g, student_counts.get(g.pk, 0)) for g in StudyGroup.objects.all()
    ]
    return render(
        request,
        "practice/teacher/overview.html",
        {"summary": summary, "queue": queue, "groups": groups},
    )


# Очередь работ «На проверке», старые сверху
@teacher_required
def queue(request):
    groups, group = _group_choice(request)
    submissions = (
        Submission.objects.filter(status__code=Status.ON_REVIEW)
        .select_related(
            "student",
            "student__group",
            "assignment",
            "assignment__topic",
            "assignment__task_type",
        )
        .order_by("submitted_at")
    )
    if group:
        submissions = submissions.filter(student__group=group)
    return render(
        request,
        "practice/teacher/queue.html",
        {"submissions": submissions, "groups": groups, "group": group},
    )


# Проверка одной работы по критериям
@teacher_required
def review(request, pk):
    submission = get_object_or_404(
        Submission.objects.select_related(
            "assignment",
            "assignment__topic",
            "assignment__task_type",
            "student",
            "student__group",
            "status",
            "reviewer",
        ),
        pk=pk,
    )
    if request.method == "POST":
        form = ReviewForm(request.POST, submission=submission)
        if form.is_valid():
            review_submission(submission, form, request.user)
            messages.success(
                request,
                f"Работа студента {full_name(submission.student)} "
                f"проверена: {submission.status.title}.",
            )
            return redirect("teacher:queue")
    else:
        form = ReviewForm(submission=submission)
    return render(
        request,
        "practice/teacher/review.html",
        {"submission": submission, "form": form},
    )


# Ведомость группы по заданиям и тестам
@teacher_required
def gradebook(request):
    groups, group = _group_choice(request, default_first=True)
    return render(
        request,
        "practice/teacher/gradebook.html",
        {
            "groups": groups,
            "group": group,
            "table": gradebook_table(group) if group else None,
            "not_submitted": Status.objects.filter(
                code=Status.NOT_SUBMITTED
            ).first(),
        },
    )


# Выгрузка ведомости группы в Excel
@teacher_required
def gradebook_xlsx(request, group_pk):
    group = get_object_or_404(StudyGroup, pk=group_pk)
    headers, rows = gradebook_xlsx_rows(gradebook_table(group))
    return xlsx_response(f"vedomost_group_{group.pk}.xlsx", headers, rows)


# Карточка студента: работы, тесты, справка
@teacher_required
def student_card(request, pk):
    student = get_object_or_404(
        User.objects.select_related("group"), pk=pk, role__code="student"
    )
    return render(
        request,
        "practice/teacher/student_card.html",
        {
            "student": student,
            "student_name": full_name(student),
            "rows": assignment_rows(student),
            "quizzes": best_quiz_results(student),
        },
    )


# Справка студента в .docx для преподавателя
@teacher_required
def student_report(request, pk):
    student = get_object_or_404(User, pk=pk, role__code="student")
    return docx_response(
        student_report_document(student), f"spravka_{student.pk}.docx"
    )


# Сводка по всем тестам курса
@teacher_required
def quiz_summary(request):
    groups, group = _group_choice(request)
    return render(
        request,
        "practice/teacher/quiz_summary.html",
        {"rows": quiz_summary_rows(group), "groups": groups, "group": group},
    )


# Разбор теста по вопросам: доля верных ответов
@teacher_required
def quiz_questions(request, pk):
    quiz = get_object_or_404(Quiz.objects.select_related("topic"), pk=pk)
    groups, group = _group_choice(request)
    return render(
        request,
        "practice/teacher/quiz_questions.html",
        {
            "quiz": quiz,
            "rows": question_stats(quiz, group),
            "groups": groups,
            "group": group,
        },
    )
