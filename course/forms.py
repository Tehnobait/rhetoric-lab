from django import forms

from .models import Question


# Динамическая форма прохождения теста по вопросам выбранного теста
class QuizForm(forms.Form):
    def __init__(self, *args, quiz, **kwargs):
        super().__init__(*args, **kwargs)
        self.questions = list(quiz.questions.prefetch_related("choices"))
        for question in self.questions:
            options = [(c.id, c.text) for c in question.choices.all()]
            attrs = {"class": "form-check-input"}
            # Для вопроса с несколькими ответами используем флажки, иначе радиокнопки
            if question.kind == Question.Kind.MULTIPLE:
                field = forms.TypedMultipleChoiceField(
                    choices=options,
                    coerce=int,
                    widget=forms.CheckboxSelectMultiple(attrs=attrs),
                )
            else:
                field = forms.TypedChoiceField(
                    choices=options,
                    coerce=int,
                    widget=forms.RadioSelect(attrs=attrs),
                )
            field.label = question.text
            field.error_messages["required"] = "Выберите ответ."
            self.fields[f"q_{question.id}"] = field

    # Преобразует очищенные данные формы в словарь для функции grade_attempt
    def get_answers(self):
        answers = {}
        for question in self.questions:
            value = self.cleaned_data[f"q_{question.id}"]
            answers[question.id] = value if isinstance(value, list) else [value]
        return answers
