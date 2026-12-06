from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models


# Тип практического упражнения (публичная речь, аргументация и т.д.)
class TaskType(models.Model):
    name = models.CharField("тип задания", max_length=100, unique=True)

    class Meta:
        verbose_name = "тип задания"
        verbose_name_plural = "типы заданий"

    def __str__(self):
        return self.name


# Критерий оценки устного или письменного выступления
class Criterion(models.Model):
    name = models.CharField("критерий оценки", max_length=150)
    max_points = models.PositiveSmallIntegerField(
        "максимальный балл", default=5,
    )
    description = models.TextField("описание", blank=True)

    class Meta:
        verbose_name = "критерий оценки"
        verbose_name_plural = "критерии оценки"

    def __str__(self):
        return f"{self.name} (до {self.max_points} б.)"


# Практическое задание по теме курса
class Assignment(models.Model):
    topic = models.ForeignKey(
        "course.Topic", on_delete=models.CASCADE,
        related_name="assignments", verbose_name="тема",
    )
    task_type = models.ForeignKey(
        TaskType, on_delete=models.PROTECT, verbose_name="тип задания",
    )
    title = models.CharField("название задания", max_length=200)
    description = models.TextField("условие задания")
    target_wpm = models.PositiveSmallIntegerField(
        "целевой темп (слов/мин)", default=120,
    )
    criteria = models.ManyToManyField(
        Criterion, related_name="assignments", verbose_name="критерии оценки",
    )

    class Meta:
        verbose_name = "практическое задание"
        verbose_name_plural = "практические задания"

    def __str__(self):
        return self.title


# Статус проверки студенческой работы
class Status(models.Model):
    SUBMITTED = "submitted"
    RETURNED = "returned"
    ACCEPTED = "accepted"

    code = models.SlugField("код", max_length=20, unique=True)
    name = models.CharField("название", max_length=50)

    class Meta:
        verbose_name = "статус работы"
        verbose_name_plural = "статусы работ"

    def __str__(self):
        return self.name


# Сданная студентом работа с текстом и прикреплённым файлом выступления
class Submission(models.Model):
    assignment = models.ForeignKey(
        Assignment, on_delete=models.CASCADE,
        related_name="submissions", verbose_name="задание",
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="submissions", verbose_name="студент",
    )
    text = models.TextField("текст выступления", blank=True)
    # Ограничиваем загрузку только безопасными аудио, видео и текстовыми форматами
    file = models.FileField(
        "файл выступления", upload_to="submissions/%Y/%m/", blank=True,
        validators=[FileExtensionValidator(
            ["mp3", "m4a", "ogg", "wav", "mp4", "webm", "docx", "pdf"]
        )],
    )
    measured_wpm = models.PositiveSmallIntegerField(
        "замеренный темп (слов/мин)", null=True, blank=True,
    )
    status = models.ForeignKey(
        Status, on_delete=models.PROTECT, verbose_name="статус",
    )
    teacher_comment = models.TextField("комментарий преподавателя", blank=True)
    submitted_at = models.DateTimeField("дата сдачи", auto_now_add=True)

    class Meta:
        verbose_name = "сданная работа"
        verbose_name_plural = "сданные работы"
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.student} – {self.assignment}"


# Оценка преподавателя по отдельному критерию для конкретной работы
class Score(models.Model):
    submission = models.ForeignKey(
        Submission, on_delete=models.CASCADE,
        related_name="scores", verbose_name="работа",
    )
    criterion = models.ForeignKey(
        Criterion, on_delete=models.PROTECT, verbose_name="критерий",
    )
    points = models.PositiveSmallIntegerField("балл", default=0)

    class Meta:
        verbose_name = "оценка по критерию"
        verbose_name_plural = "оценки по критериям"
        unique_together = ("submission", "criterion")
