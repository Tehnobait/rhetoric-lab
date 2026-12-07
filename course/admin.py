from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.forms.models import BaseInlineFormSet
from django.utils.text import Truncator

from .models import (
    AttemptAnswer, Choice, Lecture, Question, Quiz, QuizAttempt, Topic,
)


# Общее массовое действие публикации записей
@admin.action(description="Опубликовать выбранные")
def make_published(modeladmin, request, queryset):
    updated = queryset.update(is_published=True)
    modeladmin.message_user(
        request, f"Опубликовано: {updated}", messages.SUCCESS
    )


# Общее массовое действие снятия записей с публикации
@admin.action(description="Снять с публикации")
def make_unpublished(modeladmin, request, queryset):
    updated = queryset.update(is_published=False)
    modeladmin.message_user(
        request, f"Снято с публикации: {updated}", messages.WARNING
    )


# Администристрирование тем курса
@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("title", "position", "is_published")
    list_editable = ("position",)
    list_filter = ("is_published",)
    search_fields = ("title",)
    prepopulated_fields = {"slug": ("title",)}
    actions = (make_published, make_unpublished)


# Администрирование лекций курса
@admin.register(Lecture)
class LectureAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "position", "is_published", "updated_at")
    list_editable = ("position",)
    list_filter = ("topic", "is_published")
    search_fields = ("title", "content", "source")
    prepopulated_fields = {"slug": ("title",)}
    list_select_related = ("topic",)
    actions = (make_published, make_unpublished)


# Проверка корректности вариантов ответа при сохранении вопроса
class ChoiceInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        total = correct = 0
        for form in self.forms:
            data = form.cleaned_data
            if not data or data.get("DELETE"):
                continue
            total += 1
            correct += bool(data.get("is_correct"))
        if total < 2:
            raise ValidationError("Добавьте хотя бы два варианта ответа.")
        if correct == 0:
            raise ValidationError("Отметьте хотя бы один верный вариант.")
        if self.instance.kind == Question.Kind.SINGLE and correct != 1:
            raise ValidationError(
                "У вопроса с одним ответом должен быть ровно один "
                "верный вариант."
            )


# Табличная форма вариантов ответа внутри вопроса
class ChoiceInline(admin.TabularInline):
    model = Choice
    formset = ChoiceInlineFormSet
    fields = ("position", "text", "is_correct")
    extra = 3


# Администрирование тестовых вопросов
@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("short_text", "quiz", "lecture", "kind", "position")
    list_filter = ("quiz", "kind")
    search_fields = ("text",)
    list_select_related = ("quiz", "lecture")
    inlines = (ChoiceInline,)

    @admin.display(description="Вопрос")
    def short_text(self, obj):
        return Truncator(obj.text).chars(80)


# Краткий список вопросов в карточке теста
class QuestionInline(admin.TabularInline):
    model = Question
    fields = ("position", "text", "kind")
    extra = 0
    show_change_link = True


# Администрирование контрольных тестов
@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = (
        "title", "topic", "question_count",
        "pass_percent", "max_attempts", "is_published",
    )
    list_filter = ("topic", "is_published")
    search_fields = ("title",)
    list_select_related = ("topic",)
    inlines = (QuestionInline,)
    actions = (make_published, make_unpublished)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(num_questions=Count("questions"))

    @admin.display(description="Вопросов", ordering="num_questions")
    def question_count(self, obj):
        return obj.num_questions


# Просмотр ответов студента в попытке (только для чтения)
class AttemptAnswerInline(admin.TabularInline):
    model = AttemptAnswer
    fields = ("question", "choices", "is_correct")
    readonly_fields = fields
    extra = 0
    can_delete = False


# Журнал попыток тестирования (создаются только автопроверкой)
@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "user", "quiz", "correct_count", "total_count",
        "percent", "passed", "created_at",
    )
    list_filter = ("passed", "quiz")
    search_fields = ("user__username", "user__last_name")
    date_hierarchy = "created_at"
    list_select_related = ("user", "quiz")
    inlines = (AttemptAnswerInline,)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
