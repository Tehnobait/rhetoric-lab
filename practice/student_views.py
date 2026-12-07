"""Страницы личного кабинета студента."""
import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from course.models import QuizAttempt
from .exports import docx_response, student_report_document
from .forms import SubmissionForm

AUDIO_CONTENT_TYPES = {".webm": "audio/webm", ".m4a": "audio/mp4"}
from .models import Assignment, Status, Submission
from .permissions import is_teacher, role_required
from .services import assignment_rows, save_submission


# Обзор: задания по темам и счётчики по статусам
@role_required("student")
def overview(request):
    rows = assignment_rows(request.user)
    counts = {}
    for row in rows:
        if row["status"]:
            code = row["status"].code
            counts[code] = counts.get(code, 0) + 1
    summary = [
        (status, counts.get(status.code, 0))
        for status in Status.objects.all()
    ]
    return render(
        request,
        "practice/student/overview.html",
        {"rows": rows, "summary": summary},
    )


# Читает темп и время из адреса, куда их передал тренажёр
def _tempo_initial(query):
    try:
        wpm = int(query.get("wpm", ""))
        sec = int(query.get("sec", ""))
    except ValueError:
        return {}
    if 30 <= wpm <= 400 and 1 <= sec <= 3600:
        return {"tempo_wpm": wpm, "duration_sec": sec}
    return {}


# Задание: условие, тренажёр, статус, баллы и форма сдачи
@role_required("student")
def assignment_detail(request, pk):
    assignment = get_object_or_404(
        Assignment.objects.select_related("topic", "task_type"),
        pk=pk,
        is_published=True,
        topic__is_published=True,
    )
    submission = (
        Submission.objects.filter(assignment=assignment, student=request.user)
        .select_related("status")
        .first()
    )
    editable = submission is None or submission.is_editable
    if request.method == "POST":
        if not editable:
            messages.error(request, "Работа зачтена, повторная сдача закрыта.")
            return redirect("student:assignment", pk=pk)
        old_file = (
            submission.file.name if submission and submission.file else ""
        )
        form = SubmissionForm(
            request.POST,
            request.FILES,
            instance=submission,
            assignment=assignment,
        )
        if form.is_valid():
            save_submission(form, assignment, request.user, old_file)
            messages.success(request, "Работа отправлена на проверку.")
            return redirect("student:assignment", pk=pk)
    else:
        form = SubmissionForm(
            instance=submission,
            assignment=assignment,
            initial=_tempo_initial(request.GET),
        )
    scores = []
    if submission:
        scores = submission.scores.select_related("criterion").order_by(
            "criterion__position"
        )
    return render(
        request,
        "practice/student/assignment_detail.html",
        {
            "assignment": assignment,
            "submission": submission,
            "not_submitted": Status.objects.filter(
                code=Status.NOT_SUBMITTED
            ).first(),
            "form": form,
            "editable": editable,
            "scores": scores,
        },
    )


# Тренажёр темпа: выбор текста и замер без отправки работы
@role_required("student")
def trainer(request):
    texts = (
        Assignment.objects.filter(
            is_published=True,
            topic__is_published=True,
            task_type__needs_tempo=True,
        )
        .exclude(reading_text="")
        .select_related("topic")
        .order_by("topic__position", "position")
    )
    current = None
    selected = request.GET.get("a", "")
    if selected.isdigit():
        current = texts.filter(pk=int(selected)).first()
    if current is None:
        current = texts.first()
    return render(
        request,
        "practice/student/trainer.html",
        {"texts": texts, "current": current},
    )


# История попыток тестов студента
@role_required("student")
def quiz_results(request):
    attempts = (
        QuizAttempt.objects.filter(user=request.user)
        .select_related("quiz", "quiz__topic")
        .order_by("-created_at")
    )
    return render(
        request,
        "practice/student/quiz_results.html",
        {"attempts": attempts},
    )


# Проверенные работы с баллами по критериям и комментариями
@role_required("student")
def grades(request):
    submissions = (
        Submission.objects.filter(
            student=request.user, reviewed_at__isnull=False
        )
        .select_related("assignment", "assignment__topic", "status")
        .prefetch_related(
            "scores__criterion", "assignment__task_type__criteria"
        )
        .order_by("-reviewed_at")
    )
    return render(
        request,
        "practice/student/grades.html",
        {"submissions": submissions},
    )


# Отдаёт файл работы только автору и преподавателю
@login_required
def submission_file(request, pk):
    submission = get_object_or_404(Submission, pk=pk)
    if (
        submission.student_id != request.user.pk
        and not is_teacher(request.user)
    ):
        raise PermissionDenied
    if not submission.file:
        raise Http404("Файл не прикреплён")
    ext = os.path.splitext(submission.file.name)[1].lower()
    return FileResponse(
        submission.file.open("rb"),
        filename=os.path.basename(submission.file.name),
        content_type=AUDIO_CONTENT_TYPES.get(ext),
    )


# Справка о прохождении курса для самого студента
@role_required("student")
def report(request):
    return docx_response(
        student_report_document(request.user),
        f"spravka_{request.user.pk}.docx",
    )
