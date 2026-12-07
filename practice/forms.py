"""Формы практической части: сдача работы студентом и проверка преподавателем."""
from django import forms
from django.core.files.uploadedfile import UploadedFile

from accounts.forms import BootstrapMixin
from .models import Status, Submission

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


# Форма проверки: поле баллов на каждый критерий, решение и комментарий
class ReviewForm(BootstrapMixin, forms.Form):
    DECISIONS = [
        ("", "– выберите –"),
        (Status.ACCEPTED, "Зачесть"),
        (Status.REWORK, "Вернуть на доработку"),
    ]
    decision = forms.ChoiceField(label="Решение", choices=DECISIONS)
    comment = forms.CharField(
        label="Комментарий для студента",
        required=False,
        widget=forms.Textarea(attrs={"rows": 5}),
    )

    def __init__(self, *args, submission, **kwargs):
        super().__init__(*args, **kwargs)
        self.criteria = list(
            submission.assignment.task_type.criteria.order_by("position")
        )
        current = {s.criterion_id: s.value for s in submission.scores.all()}
        # Поля добавляются после BootstrapMixin, поэтому класс задаём сами
        for criterion in self.criteria:
            self.fields[f"criterion_{criterion.pk}"] = forms.IntegerField(
                label=criterion.title,
                min_value=0,
                max_value=criterion.max_score,
                initial=current.get(criterion.pk),
                widget=forms.NumberInput(attrs={"class": "form-control"}),
            )
        if not self.is_bound:
            self.initial["comment"] = submission.teacher_comment
            if submission.status.code in (Status.ACCEPTED, Status.REWORK):
                self.initial["decision"] = submission.status.code

    # Возврат на доработку без объяснения студенту не принимаем
    def clean(self):
        data = super().clean()
        comment = (data.get("comment") or "").strip()
        if data.get("decision") == Status.REWORK and not comment:
            self.add_error(
                "comment", "Объясните студенту, что нужно доработать."
            )
        return data

    # Пары «критерий – поле» для шаблона
    def criterion_rows(self):
        return [(c, self[f"criterion_{c.pk}"]) for c in self.criteria]

    # Баллы после проверки формы: {критерий: значение}
    def scores(self):
        return {
            c: self.cleaned_data[f"criterion_{c.pk}"] for c in self.criteria
        }
