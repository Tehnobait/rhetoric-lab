from django.conf import settings
from django.db import models


# Учебная тема курса по риторике
class Topic(models.Model):
    title = models.CharField("тема", max_length=200)
    description = models.TextField("описание", blank=True)
    position = models.PositiveSmallIntegerField("порядок", default=0)
    is_published = models.BooleanField("опубликована", default=False)

    class Meta:
        verbose_name = "тема"
        verbose_name_plural = "темы"
        ordering = ["position"]

    def __str__(self):
        return self.title


# Теоретическая лекция внутри выбранной темы
class Lesson(models.Model):
    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE,
        related_name="lessons", verbose_name="тема",
    )
    title = models.CharField("заголовок", max_length=200)
    body = models.TextField("текст лекции")
    position = models.PositiveSmallIntegerField("порядок", default=0)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name="lessons", verbose_name="автор",
    )
    created_at = models.DateTimeField("создана", auto_now_add=True)

    class Meta:
        verbose_name = "лекция"
        verbose_name_plural = "лекции"
        ordering = ["position"]

    def __str__(self):
        return self.title
