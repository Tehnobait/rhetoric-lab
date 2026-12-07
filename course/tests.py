from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import Role
from .models import Choice, Question, Quiz, QuizAttempt, Topic
from .services import grade_attempt, is_answer_correct

User = get_user_model()


# Общие тестовые данные: тема, тест из двух вопросов и два студента
class QuizTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        student_role = Role.objects.get(code="student")
        cls.student = User.objects.create_user(
            username="student", password="pass12345", role=student_role
        )
        cls.other = User.objects.create_user(
            username="other", password="pass12345", role=student_role
        )
        cls.topic = Topic.objects.create(
            title="Тема", slug="tema", is_published=True
        )
        cls.quiz = Quiz.objects.create(
            topic=cls.topic, title="Тест", pass_percent=50,
            max_attempts=2, is_published=True,
        )
        cls.q1 = Question.objects.create(
            quiz=cls.quiz, text="Один ответ", kind=Question.Kind.SINGLE
        )
        cls.q1_ok = Choice.objects.create(
            question=cls.q1, text="Да", is_correct=True
        )
        cls.q1_bad = Choice.objects.create(question=cls.q1, text="Нет")
        cls.q2 = Question.objects.create(
            quiz=cls.quiz, text="Несколько", kind=Question.Kind.MULTIPLE
        )
        cls.q2_a = Choice.objects.create(
            question=cls.q2, text="А", is_correct=True
        )
        cls.q2_b = Choice.objects.create(
            question=cls.q2, text="Б", is_correct=True
        )
        cls.q2_c = Choice.objects.create(question=cls.q2, text="В")

    def quiz_url(self):
        return reverse("quiz_detail", args=[self.quiz.pk])


# Проверка логики автопроверки без HTTP-запросов
class GradingTests(QuizTestBase):
    def test_single_choice(self):
        self.assertTrue(is_answer_correct(self.q1, [self.q1_ok.id]))
        self.assertFalse(is_answer_correct(self.q1, [self.q1_bad.id]))

    def test_multiple_needs_exact_set(self):
        ok = [self.q2_a.id, self.q2_b.id]
        self.assertTrue(is_answer_correct(self.q2, ok))
        self.assertFalse(is_answer_correct(self.q2, [self.q2_a.id]))
        self.assertFalse(
            is_answer_correct(self.q2, ok + [self.q2_c.id])
        )

    def test_percent_and_passed(self):
        attempt = grade_attempt(self.student, self.quiz, {
            self.q1.id: [self.q1_ok.id],
            self.q2.id: [self.q2_a.id],
        })
        self.assertEqual(attempt.correct_count, 1)
        self.assertEqual(attempt.percent, 50)
        self.assertTrue(attempt.passed)


# Проверка страниц прохождения теста и прав доступа
class QuizViewTests(QuizTestBase):
    def test_login_required(self):
        response = self.client.get(self.quiz_url())
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_post_creates_attempt(self):
        self.client.force_login(self.student)
        response = self.client.post(self.quiz_url(), {
            f"q_{self.q1.id}": self.q1_ok.id,
            f"q_{self.q2.id}": [self.q2_a.id, self.q2_b.id],
        })
        attempt = QuizAttempt.objects.get(user=self.student)
        self.assertRedirects(
            response, reverse("quiz_result", args=[attempt.pk])
        )
        self.assertEqual(attempt.percent, 100)

    def test_attempt_limit(self):
        for _ in range(2):
            grade_attempt(self.student, self.quiz, {})
        self.client.force_login(self.student)
        self.client.post(self.quiz_url(), {
            f"q_{self.q1.id}": self.q1_ok.id,
            f"q_{self.q2.id}": [self.q2_a.id],
        })
        self.assertEqual(self.quiz.attempts.count(), 2)

    def test_foreign_result_forbidden(self):
        attempt = grade_attempt(self.other, self.quiz, {})
        self.client.force_login(self.student)
        response = self.client.get(
            reverse("quiz_result", args=[attempt.pk])
        )
        self.assertEqual(response.status_code, 403)

    def test_unpublished_topic_hidden(self):
        Topic.objects.create(title="Черновик", slug="draft")
        response = self.client.get(reverse("topic_detail", args=["draft"]))
        self.assertEqual(response.status_code, 404)
