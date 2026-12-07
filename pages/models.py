from django.db import models


# Учебное объявление или новость курса
class News(models.Model):
    title = models.CharField("заголовок", max_length=200)
    text = models.TextField("текст")
    published_at = models.DateTimeField("дата публикации")
    is_published = models.BooleanField("опубликовано", default=True)

    class Meta:
        verbose_name = "объявление"
        verbose_name_plural = "объявления"
        ordering = ["-published_at"]

    def __str__(self):
        return self.title


# Термин словаря по риторике со ссылкой на научный или учебный словарь
class Term(models.Model):
    word = models.CharField("термин", max_length=100, unique=True)
    definition = models.TextField("определение")
    source = models.CharField("источник", max_length=300, blank=True)

    class Meta:
        verbose_name = "термин"
        verbose_name_plural = "словарь терминов"
        ordering = ["word"]

    def __str__(self):
        return self.word


# Пункт раздела часто задаваемых вопросов
class FaqItem(models.Model):
    question = models.CharField("вопрос", max_length=300)
    answer = models.TextField("ответ")
    position = models.PositiveSmallIntegerField("порядок", default=0)

    class Meta:
        verbose_name = "вопрос и ответ"
        verbose_name_plural = "вопросы и ответы"
        ordering = ["position"]

    def __str__(self):
        return self.question


# Обращение пользователя через форму обратной связи
class Feedback(models.Model):
    name = models.CharField("имя", max_length=100)
    email = models.EmailField("e-mail")
    subject = models.CharField("тема", max_length=200)
    message = models.TextField("сообщение")
    created_at = models.DateTimeField("получено", auto_now_add=True)
    is_processed = models.BooleanField("обработано", default=False)

    class Meta:
        verbose_name = "обращение"
        verbose_name_plural = "обращения"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} – {self.name}"
