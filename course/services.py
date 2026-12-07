from django.db import transaction

from .models import AttemptAnswer, QuizAttempt


# Ответ засчитывается при полном совпадении выбранных и верных вариантов
def is_answer_correct(question, chosen_ids):
    correct_ids = {c.id for c in question.choices.all() if c.is_correct}
    return bool(correct_ids) and set(chosen_ids) == correct_ids


# Возвращает число оставшихся попыток или None при отсутствии лимита
def attempts_left(user, quiz):
    if quiz.max_attempts == 0:
        return None
    used = quiz.attempts.filter(user=user).count()
    return max(quiz.max_attempts - used, 0)


# Проверяет тест целиком в одной транзакции и сохраняет попытку с ответами
@transaction.atomic
def grade_attempt(user, quiz, answers):
    questions = list(quiz.questions.prefetch_related("choices"))
    attempt = QuizAttempt.objects.create(
        user=user, quiz=quiz, total_count=len(questions)
    )
    correct = 0
    for question in questions:
        chosen = answers.get(question.id, [])
        ok = is_answer_correct(question, chosen)
        correct += ok
        answer = AttemptAnswer.objects.create(
            attempt=attempt, question=question, is_correct=ok
        )
        answer.choices.set(chosen)
    attempt.correct_count = correct
    attempt.percent = round(correct * 100 / len(questions)) if questions else 0
    attempt.passed = attempt.percent >= quiz.pass_percent
    attempt.save(update_fields=["correct_count", "percent", "passed"])
    return attempt
