"""Модели практической части курса: задания, критерии, сдача и оценка."""
import os
import re
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from course.models import Topic

# Слово – буквы и цифры, дефис внутри слова допустим («кто-то»)
WORD_RE = re.compile(r"\w+(?:-\w+)*")
ALLOWED_EXTENSIONS = ["mp3", "m4a", "wav", "ogg", "webm", "pdf", "docx", "txt"]
AUDIO_EXTENSIONS = {".mp3", ".m4a", ".wav", ".ogg", ".webm"}


# Считает слова в тексте; число попадает в data-words тренажёра
def count_words(text):
    return len(WORD_RE.findall(text or ""))


# Имя файла работы: случайное, без исходного названия от студента
def submission_upload_to(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"submissions/{instance.assignment_id}/{uuid.uuid4().hex}{ext}"


# Тип задания: что сдаёт студент и нужен ли замер темпа
class TaskType(models.Model):
    title = models.CharField("Название", max_length=100, unique=True)
    needs_file = models.BooleanField("Нужен файл", default=False)
    needs_tempo = models.BooleanField("Нужен замер темпа", default=False)

    class Meta:
        verbose_name = "тип задания"
        verbose_name_plural = "типы заданий"
        ordering = ["title"]

    def __str__(self):
        return self.title


# Критерий, по которому преподаватель ставит баллы вручную
class Criterion(models.Model):
    task_type = models.ForeignKey(
        TaskType,
        on_delete=models.CASCADE,
        related_name="criteria",
        verbose_name="Тип задания",
    )
    title = models.CharField("Критерий", max_length=200)
    description = models.TextField("Что проверяется", blank=True)
    max_score = models.PositiveSmallIntegerField(
        "Максимум баллов", default=5, validators=[MinValueValidator(1)],
    )
    position = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "критерий"
        verbose_name_plural = "критерии"
        ordering = ["task_type", "position"]

    def __str__(self):
        return f"{self.title} (до {self.max_score})"


# Практическое задание внутри темы курса
class Assignment(models.Model):
    topic = models.ForeignKey(
        Topic,
        on_delete=models.PROTECT,
        related_name="assignments",
        verbose_name="Тема",
    )
    task_type = models.ForeignKey(
        TaskType,
        on_delete=models.PROTECT,
        related_name="assignments",
        verbose_name="Тип задания",
    )
    title = models.CharField("Название", max_length=200)
    description = models.TextField("Условие", blank=True)
    reading_text = models.TextField("Текст для чтения вслух", blank=True)
    reading_source = models.CharField(
        "Источник текста", max_length=300, blank=True,
    )
    due_date = models.DateField("Срок сдачи", null=True, blank=True)
    position = models.PositiveSmallIntegerField("Порядок", default=0)
    is_published = models.BooleanField("Опубликовано", default=True)

    class Meta:
        verbose_name = "задание"
        verbose_name_plural = "задания"
        ordering = ["topic__position", "position"]

    def __str__(self):
        return self.title

    @property
    def words_count(self):
        return count_words(self.reading_text)


# Справочник статусов; коды зашиты в код, подписи видны в бейджах
class Status(models.Model):
    NOT_SUBMITTED = "none"
    ON_REVIEW = "review"
    REWORK = "rework"
    ACCEPTED = "accepted"

    code = models.CharField("Код", max_length=20, unique=True)
    title = models.CharField("Подпись", max_length=50)
    position = models.PositiveSmallIntegerField("Порядок", default=0)

    class Meta:
        verbose_name = "статус"
        verbose_name_plural = "статусы"
        ordering = ["position"]

    def __str__(self):
        return self.title


# Работа студента по заданию; одна запись на пару «задание – студент»
class Submission(models.Model):
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.PROTECT,
        related_name="submissions",
        verbose_name="Задание",
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="submissions",
        verbose_name="Студент",
    )
    status = models.ForeignKey(
        Status, on_delete=models.PROTECT, verbose_name="Статус",
    )
    text = models.TextField("Текст ответа", blank=True)
    file = models.FileField(
        "Файл",
        upload_to=submission_upload_to,
        blank=True,
        validators=[FileExtensionValidator(ALLOWED_EXTENSIONS)],
    )
    tempo_wpm = models.PositiveSmallIntegerField(
        "Темп, слов/мин",
        null=True,
        blank=True,
        help_text="Заполняется тренажёром темпа, справочная величина",
    )
    duration_sec = models.PositiveSmallIntegerField(
        "Время чтения, с", null=True, blank=True,
    )
    teacher_comment = models.TextField("Комментарий преподавателя", blank=True)
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_submissions",
        verbose_name="Проверил",
    )
    submitted_at = models.DateTimeField("Отправлена", default=timezone.now)
    reviewed_at = models.DateTimeField("Проверена", null=True, blank=True)

    class Meta:
        verbose_name = "работа студента"
        verbose_name_plural = "работы студентов"
        ordering = ["-submitted_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["assignment", "student"],
                name="one_submission_per_student",
            ),
        ]

    def __str__(self):
        return f"{self.student} – {self.assignment}"

    @property
    def is_editable(self):
        return self.status.code != Status.ACCEPTED

    @property
    def is_audio(self):
        ext = os.path.splitext(self.file.name)[1].lower()
        return bool(self.file) and ext in AUDIO_EXTENSIONS

    # Сумма баллов; использует prefetch_related("scores"), если он есть
    def total_score(self):
        return sum(score.value for score in self.scores.all())

    # Максимум по всем критериям типа задания
    def max_score(self):
        criteria = self.assignment.task_type.criteria.all()
        return sum(criterion.max_score for criterion in criteria)


# Баллы по одному критерию для одной работы
class Score(models.Model):
    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name="scores",
        verbose_name="Работа",
    )
    criterion = models.ForeignKey(
        Criterion, on_delete=models.PROTECT, verbose_name="Критерий",
    )
    value = models.PositiveSmallIntegerField("Баллы")

    class Meta:
        verbose_name = "оценка по критерию"
        verbose_name_plural = "оценки по критериям"
        constraints = [
            models.UniqueConstraint(
                fields=["submission", "criterion"],
                name="one_score_per_criterion",
            ),
        ]

    def __str__(self):
        return f"{self.criterion.title}: {self.value}"

    # Не даёт поставить баллов больше максимума критерия
    def clean(self):
        if self.criterion_id and self.value > self.criterion.max_score:
            raise ValidationError(
                f"Максимум по критерию – {self.criterion.max_score}."
            )
