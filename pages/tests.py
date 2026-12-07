from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from course.models import Topic
from practice.models import Assignment, TaskType
from .models import Feedback, News


# Проверка доступности 13 публичных страниц, хлебных крошек и подвала
class PublicPagesTests(TestCase):
    URL_NAMES = (
        "home", "about", "topic_list", "trainer", "glossary",
        "news_list", "faq", "teachers", "contacts", "login", "register",
    )

    @classmethod
    def setUpTestData(cls):
        cls.news = News.objects.create(
            title="Первое занятие", text="Текст",
            published_at=timezone.now(),
        )
        cls.topic = Topic.objects.create(
            title="Тестовая тема", slug="test-tema", is_published=True,
        )

    # Формирует список всех 13 публичных адресов для проверки
    def all_urls(self):
        urls = [reverse(name) for name in self.URL_NAMES]
        urls.append(reverse("news_detail", args=[self.news.pk]))
        urls.append(reverse("topic_detail", args=[self.topic.slug]))
        return urls

    def test_pages_open_without_login(self):
        for url in self.all_urls():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Бразицкий П.А.")
                self.assertContains(response, 'class="breadcrumb"')

    def test_feedback_saved_and_message_shown(self):
        data = {
            "name": "Пётр", "email": "petr@example.com",
            "subject": "Вопрос", "message": "Когда зачёт?",
        }
        response = self.client.post(reverse("contacts"), data, follow=True)
        self.assertEqual(Feedback.objects.count(), 1)
        self.assertContains(response, "Сообщение отправлено")


# Главная страница и публичный тренажёр
class HomeAndTrainerTests(TestCase):
    def test_home_shows_only_published_news(self):
        News.objects.create(
            title="Открыт приём работ",
            text="Текст",
            published_at=timezone.now(),
        )
        News.objects.create(
            title="Черновик объявления",
            text="Текст",
            published_at=timezone.now(),
            is_published=False,
        )
        response = self.client.get("/")
        self.assertContains(response, "Открыт приём работ")
        self.assertNotContains(response, "Черновик объявления")

    def test_public_trainer_without_transfer(self):
        topic = Topic.objects.create(
            title="Тема", slug="tema", is_published=True
        )
        task_type = TaskType.objects.create(title="Чтение", needs_tempo=True)
        Assignment.objects.create(
            topic=topic,
            task_type=task_type,
            title="Чтение",
            reading_text="Раз два",
        )
        response = self.client.get(reverse("trainer"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'data-action="transfer"')
