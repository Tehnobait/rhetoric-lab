"""Тесты кабинета преподавателя, проверки работ и выгрузок."""
from io import BytesIO

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from course.models import Quiz, QuizAttempt, Topic
from docx import Document

from accounts.models import Role, StudyGroup
from course.models import Topic
from practice.exports import DOCX_TYPE
from practice.models import (
    Assignment, Criterion, Score, Status, Submission, TaskType,
)

User = get_user_model()


# Создаёт пользователя с ролью и, при необходимости, группой
def make_user(username, role_code, **extra):
    role, _ = Role.objects.get_or_create(
        code=role_code, defaults={"name": role_code}
    )
    return User.objects.create_user(
        username=username, password="pass12345", role=role, **extra,
    )


# Проверка работ, права и выгрузки
class TeacherCabinetTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.group = StudyGroup.objects.create(name="ИДО-23", year=2023)
        cls.teacher = make_user("teacher1", "teacher")
        cls.student = make_user(
            "student1",
            "student",
            group=cls.group,
            last_name="Иванова",
            first_name="Анна",
        )
        topic = Topic.objects.create(
            title="Тема", slug="tema", is_published=True
        )
        task_type = TaskType.objects.create(title="Анализ")
        cls.criteria = [
            Criterion.objects.create(
                task_type=task_type, title="Логика", max_score=5, position=1
            ),
            Criterion.objects.create(
                task_type=task_type, title="Термины", max_score=5, position=2
            ),
        ]
        assignment = Assignment.objects.create(
            topic=topic, task_type=task_type, title="Анализ речи"
        )
        cls.submission = Submission.objects.create(
            assignment=assignment,
            student=cls.student,
            status=Status.objects.get(code=Status.ON_REVIEW),
            text="Ответ",
        )

    def setUp(self):
        self.client.force_login(self.teacher)

    # Отправляет форму проверки с баллами по двум критериям
    def post_review(self, values, decision, comment=""):
        data = {
            f"criterion_{c.pk}": v for c, v in zip(self.criteria, values)
        }
        data.update({"decision": decision, "comment": comment})
        url = reverse("teacher:review", args=[self.submission.pk])
        return self.client.post(url, data)

    def test_student_cannot_open_teacher_cabinet(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("teacher:overview"))
        self.assertEqual(response.status_code, 403)

    def test_review_accepts_work(self):
        self.post_review([4, 5], Status.ACCEPTED)
        self.submission.refresh_from_db()
        self.assertEqual(self.submission.status.code, Status.ACCEPTED)
        self.assertEqual(self.submission.reviewer, self.teacher)
        self.assertEqual(
            Score.objects.filter(submission=self.submission).count(), 2
        )

    def test_score_above_max_rejected(self):
        self.post_review([7, 5], Status.ACCEPTED)
        self.submission.refresh_from_db()
        self.assertEqual(self.submission.status.code, Status.ON_REVIEW)
        self.assertFalse(Score.objects.exists())

    def test_rework_needs_comment(self):
        response = self.post_review([3, 3], Status.REWORK)
        self.assertContains(response, "Объясните студенту")

    def test_gradebook_xlsx_download(self):
        url = reverse("teacher:gradebook_xlsx", args=[self.group.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("spreadsheetml", response["Content-Type"])

    def test_student_report_docx(self):
        url = reverse("teacher:student_report", args=[self.student.pk])
        response = self.client.get(url)
        document = Document(BytesIO(response.content))
        text = "\n".join(p.text for p in document.paragraphs)
        self.assertIn("Иванова", text)

    def test_student_downloads_own_report(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("student:report"))
        self.assertEqual(response["Content-Type"], DOCX_TYPE)

    def test_quiz_summary_opens(self):
        response = self.client.get(reverse("teacher:quiz_summary"))
        self.assertEqual(response.status_code, 200)

    def test_quiz_summary_with_attempts_opens(self):
        quiz = Quiz.objects.create(
            topic=self.submission.assignment.topic,
            title="Тест по риторике",
            is_published=True,
        )
        QuizAttempt.objects.create(
            user=self.student,
            quiz=quiz,
            correct_count=4,
            total_count=5,
            percent=80,
            passed=True,
        )
        response = self.client.get(reverse("teacher:quiz_summary"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Тест по риторике")
        self.assertContains(
            response, reverse("teacher:quiz_questions", args=[quiz.pk])
        )
