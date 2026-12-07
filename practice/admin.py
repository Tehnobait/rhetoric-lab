"""Админка практической части: типы заданий, задания, статусы, работы."""
from django.contrib import admin

from .models import Assignment, Criterion, Score, Status, Submission, TaskType


# Критерии редактируются на странице типа задания
class CriterionInline(admin.TabularInline):
    model = Criterion
    extra = 1
    fields = ("position", "title", "max_score", "description")


# Типы заданий с их критериями
@admin.register(TaskType)
class TaskTypeAdmin(admin.ModelAdmin):
    list_display = ("title", "needs_file", "needs_tempo")
    inlines = [CriterionInline]


# Задания тем; число слов текста считается автоматически
@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "title", "topic", "task_type", "due_date", "is_published",
    )
    list_filter = ("topic", "task_type", "is_published")
    search_fields = ("title",)
    readonly_fields = ("words_in_text",)
    fields = (
        "topic", "task_type", "title", "description",
        "reading_text", "reading_source", "words_in_text",
        "due_date", "position", "is_published",
    )

    @admin.display(description="Слов в тексте")
    def words_in_text(self, obj):
        return obj.words_count


# Статусы: коды используются в коде, поэтому их нельзя менять и удалять
@admin.register(Status)
class StatusAdmin(admin.ModelAdmin):
    list_display = ("title", "code", "position")
    readonly_fields = ("code",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# Баллы по критериям внутри работы
class ScoreInline(admin.TabularInline):
    model = Score
    extra = 0


# Работы студентов с массовыми действиями
@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "assignment", "student", "status", "submitted_at", "reviewed_at",
    )
    list_filter = ("status", "assignment__topic", "student__group")
    search_fields = (
        "student__username", "student__last_name", "assignment__title",
    )
    inlines = [ScoreInline]
    actions = ("accept", "return_back")

    # Изменяет статус выбранных работ по коду из справочника статусов
    def _set_status(self, request, queryset, code):
        status = Status.objects.get(code=code)
        count = queryset.update(status=status)
        self.message_user(request, f"«{status.title}»: {count} работ.")

    @admin.action(description="Зачесть выбранные работы")
    def accept(self, request, queryset):
        self._set_status(request, queryset, Status.ACCEPTED)

    @admin.action(description="Вернуть на доработку")
    def return_back(self, request, queryset):
        self._set_status(request, queryset, Status.REWORK)
