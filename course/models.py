from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


# Тема курса – верхний уровень: к ней привязаны лекции и тесты
class Topic(models.Model):
    title = models.CharField("Название", max_length=200)
    slug = models.SlugField("Адрес", max_length=200, unique=True)
    description = models.TextField("Краткое описание", blank=True)
    position = models.PositiveIntegerField("Порядок", default=0)
    is_published = models.BooleanField("Опубликована", default=False)

    class Meta:
        ordering = ("position", "title")
        verbose_name = "тема"
        verbose_name_plural = "темы"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("topic_detail", args=[self.slug])


# Лекция внутри темы с указанием первоисточника
class Lecture(models.Model):
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name="lectures",
        verbose_name="Тема",
    )
    title = models.CharField("Название", max_length=200)
    slug = models.SlugField("Адрес", max_length=200)
    content = models.TextField("Текст лекции")
    source = models.CharField("Источник", max_length=300, blank=True)
    source_url = models.URLField("Ссылка на источник", blank=True)
    position = models.PositiveIntegerField("Порядок", default=0)
    is_published = models.BooleanField("Опубликована", default=False)
    updated_at = models.DateTimeField("Изменена", auto_now=True)

    class Meta:
        ordering = ("position", "pk")
        verbose_name = "лекция"
        verbose_name_plural = "лекции"
        constraints = [
            # Адрес лекции уникален только в пределах своей темы
            models.UniqueConstraint(
                fields=("topic", "slug"),
                name="unique_lecture_slug_in_topic",
            ),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("lecture_detail", args=[self.topic.slug, self.slug])


# Тест по теме: проходной балл в процентах и лимит попыток
class Quiz(models.Model):
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name="quizzes",
        verbose_name="Тема",
    )
    title = models.CharField("Название", max_length=200)
    description = models.TextField("Описание", blank=True)
    pass_percent = models.PositiveSmallIntegerField(
        "Проходной балл, %",
        default=60,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
    )
    max_attempts = models.PositiveSmallIntegerField(
        "Число попыток",
        default=3,
        help_text="0 – без ограничений",
    )
    position = models.PositiveIntegerField("Порядок", default=0)
    is_published = models.BooleanField("Опубликован", default=False)

    class Meta:
        ordering = ("position", "pk")
        verbose_name = "тест"
        verbose_name_plural = "тесты"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("quiz_detail", args=[self.pk])


# Вопрос теста, привязанный к лекции для проверки по первоисточнику
class Question(models.Model):
    # Тип вопроса определяет виджет: радиокнопки или флажки
    class Kind(models.TextChoices):
        SINGLE = "single", "Один правильный ответ"
        MULTIPLE = "multiple", "Несколько правильных ответов"

    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name="questions",
        verbose_name="Тест",
    )
    lecture = models.ForeignKey(
        Lecture,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="questions",
        verbose_name="Лекция-источник",
    )
    text = models.TextField("Текст вопроса")
    kind = models.CharField(
        "Тип",
        max_length=10,
        choices=Kind.choices,
        default=Kind.SINGLE,
    )
    position = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        ordering = ("position", "pk")
        verbose_name = "вопрос"
        verbose_name_plural = "вопросы"

    def __str__(self):
        return self.text[:80]


# Вариант ответа; флаг is_correct студенту не показывается
class Choice(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="choices",
        verbose_name="Вопрос",
    )
    text = models.CharField("Вариант", max_length=300)
    is_correct = models.BooleanField("Верный", default=False)
    position = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        ordering = ("position", "pk")
        verbose_name = "вариант ответа"
        verbose_name_plural = "варианты ответа"

    def __str__(self):
        return self.text


# Одна попытка прохождения теста; PROTECT запрещает удаление теста с результатами
class QuizAttempt(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quiz_attempts",
        verbose_name="Студент",
    )
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.PROTECT,
        related_name="attempts",
        verbose_name="Тест",
    )
    correct_count = models.PositiveSmallIntegerField(
        "Верных ответов", default=0
    )
    total_count = models.PositiveSmallIntegerField(
        "Всего вопросов", default=0
    )
    percent = models.PositiveSmallIntegerField("Результат, %", default=0)
    passed = models.BooleanField("Зачтено", default=False)
    created_at = models.DateTimeField("Дата", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "результат теста"
        verbose_name_plural = "результаты тестов"

    def __str__(self):
        return f"{self.user} – {self.quiz} ({self.percent} %)"


# Ответ студента на конкретный вопрос внутри попытки
class AttemptAnswer(models.Model):
    attempt = models.ForeignKey(
        QuizAttempt,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="Попытка",
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.PROTECT,
        verbose_name="Вопрос",
    )
    choices = models.ManyToManyField(
        Choice, blank=True, verbose_name="Выбранные варианты"
    )
    is_correct = models.BooleanField("Верно", default=False)

    class Meta:
        verbose_name = "ответ"
        verbose_name_plural = "ответы"

    def __str__(self):
        return f"{self.question} – {'верно' if self.is_correct else 'неверно'}"
