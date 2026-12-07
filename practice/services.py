"""Сервисные функции практической части: статусы заданий и сдача работ."""
from django.db import transaction

from .models import Assignment, Status, Submission


# Задания опубликованных тем с работой студента и её статусом
def assignment_rows(student):
    statuses = {status.code: status for status in Status.objects.all()}
    submissions = {
        sub.assignment_id: sub
        for sub in Submission.objects.filter(student=student).select_related(
            "status"
        )
    }
    assignments = (
        Assignment.objects.filter(is_published=True, topic__is_published=True)
        .select_related("topic", "task_type")
        .order_by("topic__position", "topic_id", "position")
    )
    rows = []
    for assignment in assignments:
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
