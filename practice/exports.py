"""Справка студента о прохождении курса в формате .docx."""
from io import BytesIO

from django.http import HttpResponse
from django.utils import timezone
from docx import Document

from .services import assignment_rows, best_quiz_results, full_name

DOCX_TYPE = (
    "application/vnd.openxmlformats-officedocument"
    ".wordprocessingml.document"
)


# Добавляет таблицу с жирной шапкой
def _add_table(document, headers, rows):
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for cell, text in zip(table.rows[0].cells, headers):
        cell.text = text
        cell.paragraphs[0].runs[0].bold = True
    for values in rows:
        for cell, value in zip(table.add_row().cells, values):
            cell.text = str(value)
    return table


# Собирает документ справки по данным кабинета
def student_report_document(student):
    document = Document()
    document.add_heading("Справка о прохождении курса «Риторика»", level=1)
    document.add_paragraph(f"Студент: {full_name(student)}")
    document.add_paragraph(f"Группа: {student.group or '–'}")
    document.add_paragraph(
        f"Дата формирования: {timezone.localdate():%d.%m.%Y}"
    )
    document.add_heading("Практические задания", level=2)
    rows = []
    for number, row in enumerate(assignment_rows(student), start=1):
        submission = row["submission"]
        score = "–"
        if submission and submission.reviewed_at:
            score = f"{submission.total_score()} / {submission.max_score()}"
        rows.append(
            [
                number,
                row["assignment"].topic.title,
                row["assignment"].title,
                row["status"].title,
                score,
            ]
        )
    _add_table(document, ["№", "Тема", "Задание", "Статус", "Баллы"], rows)
    document.add_heading("Тесты", level=2)
    quiz_rows = []
    for number, row in enumerate(best_quiz_results(student), start=1):
        best = f"{row['best']} %" if row["best"] is not None else "–"
        result = "Зачтено" if row["passed"] else "Не зачтено"
        quiz_rows.append(
            [number, row["quiz"].title, row["attempts"], best, result]
        )
    _add_table(
        document,
        ["№", "Тест", "Попыток", "Лучший результат", "Итог"],
        quiz_rows,
    )
    document.add_paragraph()
    document.add_paragraph(
        "Баллы за практические задания выставлены преподавателем вручную "
        "по критериям. Результаты тестов – лучшая попытка студента."
    )
    document.add_paragraph("Преподаватель: ____________ / ____________")
    return document


# Отдаёт документ браузеру как файл
def docx_response(document, filename):
    buffer = BytesIO()
    document.save(buffer)
    response = HttpResponse(buffer.getvalue(), content_type=DOCX_TYPE)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
