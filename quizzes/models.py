from django.conf import settings
from django.db import models


# Контрольный тест по теме курса
class Quiz(models.Model):
    topic = models.ForeignKey(
        "course.Topic", on_delete=models.CASCADE,
        related_name="quizzes", verbose_name="тема",
    )
    title = models.CharField("название теста", max_length=200)
    pass_score = models.PositiveSmallIntegerField(
        "проходной балл (%)", default=70,
    )
    is_published = models.BooleanField("опубликован", default=False)

    class Meta:
        verbose_name = "тест"
        verbose_name_plural = "тесты"

    def __str__(self):
        return self.title


# Вопрос тестового задания
class Question(models.Model):
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE,
        related_name="questions", verbose_name="тест",
    )
    text = models.TextField("текст вопроса")
    position = models.PositiveSmallIntegerField("порядок", default=0)

    class Meta:
        verbose_name = "вопрос"
        verbose_name_plural = "вопросы"
        ordering = ["position"]

    def __str__(self):
        return self.text[:60]


# Вариант ответа на тестовый вопрос
class Option(models.Model):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE,
        related_name="options", verbose_name="вопрос",
    )
    text = models.CharField("вариант ответа", max_length=300)
    is_correct = models.BooleanField("правильный ответ", default=False)

    class Meta:
        verbose_name = "вариант ответа"
        verbose_name_plural = "варианты ответов"

    def __str__(self):
        return self.text[:60]


# Попытка прохождения теста студентом
class Attempt(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="quiz_attempts", verbose_name="студент",
    )
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE,
        related_name="attempts", verbose_name="тест",
    )
    score = models.PositiveSmallIntegerField("результат (%)", default=0)
    passed = models.BooleanField("зачтено", default=False)
    finished_at = models.DateTimeField("дата прохождения", auto_now_add=True)

    class Meta:
        verbose_name = "попытка тестирования"
        verbose_name_plural = "попытки тестирования"
        ordering = ["-finished_at"]

    def __str__(self):
        return f"{self.student} – {self.quiz} ({self.score}%)"


# Выбранный студентом ответ на конкретный вопрос в попытке
class Answer(models.Model):
    attempt = models.ForeignKey(
        Attempt, on_delete=models.CASCADE,
        related_name="answers", verbose_name="попытка",
    )
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, verbose_name="вопрос",
    )
    selected_option = models.ForeignKey(
        Option, on_delete=models.CASCADE, verbose_name="выбранный вариант",
    )

    class Meta:
        verbose_name = "ответ студента"
        verbose_name_plural = "ответы студентов"
