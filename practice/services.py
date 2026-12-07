"""Сервисные функции практической части: статусы, проверка, сводки."""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Avg, Count, Max, Q, Sum
from django.utils import timezone

from course.models import AttemptAnswer, Question, Quiz, QuizAttempt
from .models import Assignment, Score, Status, Submission

User = get_user_model()

# Ниже этой доли верных ответов вопрос стоит перечитать по лекции
LOW_RATE = 40


# «Фамилия Имя» или логин, если ФИО не заполнено
def full_name(user):
    name = f"{user.last_name} {user.first_name}".strip()
    return name or user.username


# Опубликованные задания с максимумом баллов по критериям
def published_assignments():
    return (
        Assignment.objects.filter(is_published=True, topic__is_published=True)
        .select_related("topic", "task_type")
        .annotate(max_total=Sum("task_type__criteria__max_score"))
        .order_by("topic__position", "topic_id", "position")
    )


# Опубликованные тесты в порядке тем
def published_quizzes():
    return (
        Quiz.objects.filter(is_published=True, topic__is_published=True)
        .select_related("topic")
        .order_by("topic__position", "topic_id", "position")
    )


# Задания с текстом для чтения: для тренажёра в кабинете и на сайте
def tempo_texts():
    return (
        Assignment.objects.filter(
            is_published=True,
            topic__is_published=True,
            task_type__needs_tempo=True,
        )
        .exclude(reading_text="")
        .select_related("topic")
        .order_by("topic__position", "position")
    )


# Задания опубликованных тем с работой студента и её статусом
def assignment_rows(student):
    statuses = {status.code: status for status in Status.objects.all()}
    submissions = {
        sub.assignment_id: sub
        for sub in Submission.objects.filter(student=student).select_related(
            "status"
        )
    }
    rows = []
    for assignment in published_assignments():
        submission = submissions.get(assignment.pk)
        status = (
            submission.status
            if submission
            else statuses.get(Status.NOT_SUBMITTED)
        )
        rows.append(
            {
                "assignment": assignment,
                "submission": submission,
                "status": status,
            }
        )
    return rows


# Сохраняет работу, ставит «На проверке» и удаляет заменённый файл
@transaction.atomic
def save_submission(form, assignment, student, old_file_name=""):
    submission = form.save(commit=False)
    submission.assignment = assignment
    submission.student = student
    submission.status = Status.objects.get(code=Status.ON_REVIEW)
    submission.save()
    new_name = submission.file.name if submission.file else ""
    if old_file_name and old_file_name != new_name:
        storage = submission.file.storage
        transaction.on_commit(lambda: storage.delete(old_file_name))
    return submission


# Сохраняет баллы по критериям, решение и комментарий преподавателя
@transaction.atomic
def review_submission(submission, form, reviewer):
    for criterion, value in form.scores().items():
        Score.objects.update_or_create(
            submission=submission,
            criterion=criterion,
            defaults={"value": value},
        )
    submission.status = Status.objects.get(
        code=form.cleaned_data["decision"]
    )
    submission.teacher_comment = form.cleaned_data["comment"].strip()
    submission.reviewer = reviewer
    submission.reviewed_at = timezone.now()
    submission.save(
        update_fields=[
            "status", "teacher_comment", "reviewer", "reviewed_at",
        ]
    )
    return submission


# Лучший результат студента по каждому опубликованному тесту
def best_quiz_results(student):
    stats = {
        row["quiz"]: row
        for row in QuizAttempt.objects.filter(user=student)
        .order_by()
        .values("quiz")
        .annotate(
            best=Max("percent"),
            attempts=Count("id"),
            passed_count=Count("id", filter=Q(passed=True)),
        )
    }
    results = []
    for quiz in published_quizzes():
        row = stats.get(quiz.pk, {})
        results.append(
            {
                "quiz": quiz,
                "best": row.get("best"),
                "attempts": row.get("attempts", 0),
                "passed": row.get("passed_count", 0) > 0,
            }
        )
    return results


# Ведомость группы: строка на студента, ячейка на задание
def gradebook_table(group):
    students = list(
        User.objects.filter(group=group, role__code="student").order_by(
            "last_name", "first_name", "username"
        )
    )
    assignments = list(published_assignments())
    quizzes = list(published_quizzes())
    submissions = (
        Submission.objects.filter(
            student__in=students, assignment__in=assignments
        )
        .select_related("status")
        .annotate(total=Sum("scores__value"))
    )
    by_pair = {(s.student_id, s.assignment_id): s for s in submissions}
    passed_pairs = set(
        QuizAttempt.objects.filter(
            user__in=students, quiz__in=quizzes, passed=True
        ).values_list("user_id", "quiz_id")
    )
    rows = []
    for student in students:
        cells = [
            {"assignment": a, "submission": by_pair.get((student.pk, a.pk))}
            for a in assignments
        ]
        accepted = sum(
            1
            for cell in cells
            if cell["submission"]
            and cell["submission"].status.code == Status.ACCEPTED
        )
        quizzes_passed = sum(
            1 for quiz in quizzes if (student.pk, quiz.pk) in passed_pairs
        )
        rows.append(
            {
                "student": student,
                "cells": cells,
                "accepted": accepted,
                "quizzes_passed": quizzes_passed,
            }
        )
    return {
        "group": group,
        "assignments": assignments,
        "quizzes": quizzes,
        "rows": rows,
    }


# Текст ячейки ведомости для Excel
def _cell_text(submission, assignment):
    if submission is None:
        return "Ответ не представлен"
    text = submission.status.title
    if submission.total is not None:
        text += f" ({submission.total}/{assignment.max_total or 0})"
    return text


# Заголовки и строки ведомости для xlsx_response
def gradebook_xlsx_rows(table):
    total_assignments = len(table["assignments"])
    total_quizzes = len(table["quizzes"])
    headers = (
        ["№", "Студент"]
        + [a.title for a in table["assignments"]]
        + ["Зачтено работ", "Сдано тестов"]
    )
    rows = []
    for number, row in enumerate(table["rows"], start=1):
        cells = [
            _cell_text(c["submission"], c["assignment"])
            for c in row["cells"]
        ]
        rows.append(
            [
                number,
                full_name(row["student"]),
                *cells,
                f"{row['accepted']} из {total_assignments}",
                f"{row['quizzes_passed']} из {total_quizzes}",
            ]
        )
    return headers, rows


# Сводка по тестам: попытки, студенты, сдавшие, средний процент
def quiz_summary_rows(group=None):
    attempts = QuizAttempt.objects.all()
    if group:
        attempts = attempts.filter(user__group=group)
    stats = {
        row["quiz"]: row
        for row in attempts.order_by()
        .values("quiz")
        .annotate(
            attempts=Count("id"),
            students=Count("user", distinct=True),
            passed=Count("user", distinct=True, filter=Q(passed=True)),
            avg_percent=Avg("percent"),
        )
    }
    return [
        {"quiz": quiz, **stats.get(quiz.pk, {})}
        for quiz in published_quizzes()
    ]


# Доля верных ответов по каждому вопросу теста
def question_stats(quiz, group=None):
    answers = AttemptAnswer.objects.filter(attempt__quiz=quiz)
    if group:
        answers = answers.filter(attempt__user__group=group)
    stats = {
        row["question"]: row
        for row in answers.order_by()
        .values("question")
        .annotate(
            total=Count("id"),
            correct=Count("id", filter=Q(is_correct=True)),
        )
    }
    rows = []
    for question in Question.objects.filter(quiz=quiz).order_by("position"):
        row = stats.get(question.pk, {})
        total = row.get("total", 0)
        correct = row.get("correct", 0)
        rate = round(correct * 100 / total) if total else None
        rows.append(
            {
                "question": question,
                "total": total,
                "correct": correct,
                "rate": rate,
                "low": rate is not None and rate < LOW_RATE,
            }
        )
    return rows
