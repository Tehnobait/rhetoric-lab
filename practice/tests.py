"""Тесты кабинета студента и сдачи работ."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import Role
from course.models import Topic
from practice.models import (
    Assignment, Status, Submission, TaskType, count_words,
)

User = get_user_model()


# Создаёт пользователя с ролью по её коду
def make_user(username, role_code):
    role, _ = Role.objects.get_or_create(
        code=role_code, defaults={"name": role_code}
    )
    return User.objects.create_user(
        username=username, password="pass12345", role=role,
    )


# Подсчёт слов для тренажёра
class CountWordsTests(TestCase):
    def test_dash_is_not_word_and_hyphen_joins(self):
        text = "Сергей Иванович – кто-то в 17.. году"
        self.assertEqual(count_words(text), 6)


# Кабинет студента: доступ, сдача, блокировка, файлы, тренажёр
class StudentCabinetTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = make_user("student1", "student")
        cls.other = make_user("student2", "student")
        cls.teacher = make_user("teacher1", "teacher")
        cls.topic = Topic.objects.create(
            title="Тема",
            slug="tema",
            description="Описание",
            is_published=True,
        )
        text_type = TaskType.objects.create(title="Письменный анализ")
        cls.assignment = Assignment.objects.create(
            topic=cls.topic, task_type=text_type, title="Анализ",
        )
        cls.detail_url = reverse(
            "student:assignment", args=[cls.assignment.pk]
        )

    def setUp(self):
        self.client.force_login(self.student)

    def test_guest_redirected_to_login(self):
        self.client.logout()
        response = self.client.get(reverse("student:overview"))
        self.assertEqual(response.status_code, 302)

    def test_teacher_cannot_open_student_cabinet(self):
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("student:overview"))
        self.assertEqual(response.status_code, 403)

    def test_not_submitted_status_shown(self):
        response = self.client.get(reverse("student:overview"))
        self.assertContains(response, "Ответ не представлен")

    def test_text_submission_goes_to_review(self):
        self.client.post(self.detail_url, {"text": "Мой анализ"})
        submission = Submission.objects.get(student=self.student)
        self.assertEqual(submission.status.code, Status.ON_REVIEW)

    def test_empty_submission_rejected(self):
        response = self.client.post(self.detail_url, {"text": "  "})
        self.assertContains(response, "Добавьте текст ответа")
        self.assertFalse(Submission.objects.exists())

    def test_accepted_submission_locked(self):
        submission = Submission.objects.create(
            assignment=self.assignment,
            student=self.student,
            status=Status.objects.get(code=Status.ACCEPTED),
            text="старое",
        )
        self.client.post(self.detail_url, {"text": "новое"})
        submission.refresh_from_db()
        self.assertEqual(submission.text, "старое")

    def test_foreign_file_forbidden(self):
        submission = Submission.objects.create(
            assignment=self.assignment,
            student=self.other,
            status=Status.objects.get(code=Status.ON_REVIEW),
            text="чужое",
        )
        url = reverse("student:file", args=[submission.pk])
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_tempo_prefilled_from_trainer(self):
        tempo_type = TaskType.objects.create(
            title="Чтение", needs_file=True, needs_tempo=True,
        )
        reading = Assignment.objects.create(
            topic=self.topic,
            task_type=tempo_type,
            title="Чтение",
            reading_text="Раз два три",
        )
        url = reverse("student:assignment", args=[reading.pk])
        response = self.client.get(url, {"wpm": "125", "sec": "40"})
        self.assertEqual(response.context["form"].initial["tempo_wpm"], 125)
