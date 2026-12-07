"""Форма сдачи практической работы."""
from django import forms
from django.core.files.uploadedfile import UploadedFile

from accounts.forms import BootstrapMixin
from .models import Submission

MAX_UPLOAD_MB = 20


# Поля формы зависят от типа задания: файл и темп только там, где нужны
class SubmissionForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Submission
        fields = ["text", "file", "tempo_wpm", "duration_sec"]
        widgets = {
            "text": forms.Textarea(attrs={"rows": 8}),
            "tempo_wpm": forms.NumberInput(attrs={"readonly": True}),
            "duration_sec": forms.NumberInput(attrs={"readonly": True}),
        }

    def __init__(self, *args, assignment, **kwargs):
        super().__init__(*args, **kwargs)
        self.assignment = assignment
        task_type = assignment.task_type
        if not task_type.needs_file:
            del self.fields["file"]
        if not task_type.needs_tempo:
            del self.fields["tempo_wpm"]
            del self.fields["duration_sec"]

    # Ограничивает размер нового файла
    def clean_file(self):
        file = self.cleaned_data.get("file")
        if isinstance(file, UploadedFile):
            if file.size > MAX_UPLOAD_MB * 1024 * 1024:
                raise forms.ValidationError(
                    f"Файл больше {MAX_UPLOAD_MB} МБ."
                )
        return file

    # Пустую работу не принимаем; для записи речи нужен файл
    def clean(self):
        data = super().clean()
        text = (data.get("text") or "").strip()
        file = data.get("file")
        if self.assignment.task_type.needs_file and not file:
            self.add_error("file", "Для этого задания нужна запись.")
        elif not text and not file:
            raise forms.ValidationError(
                "Добавьте текст ответа или прикрепите файл."
            )
        return data
