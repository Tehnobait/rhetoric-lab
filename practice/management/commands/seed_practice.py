"""Заполняет практическую часть: типы заданий, критерии и задания."""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from course.models import Topic
from practice.models import Assignment, Criterion, TaskType

READING_TEXT = (
    "Отец мой Андрей Петрович Гринёв в молодости своей служил при графе "
    "Минихе и вышел в отставку премьер-майором в 17.. году. С тех пор жил "
    "он в своей Симбирской деревне, где и женился на девице Авдотье "
    "Васильевне Ю., дочери бедного тамошнего дворянина. Нас было девять "
    "человек детей. Все мои братья и сестры умерли во младенчестве.\n\n"
    "Матушка была ещё мною брюхата, как уже я был записан в Семёновский "
    "полк сержантом, по милости майора гвардии князя Б., близкого нашего "
    "родственника. Если бы паче всякого чаяния матушка родила дочь, то "
    "батюшка объявил бы куда следовало о смерти неявившегося сержанта, "
    "и дело тем бы и кончилось. Я считался в отпуску до окончания наук. "
    "В то время воспитывались мы не по-нонешнему. С пятилетнего возраста "
    "отдан я был на руки стремянному Савельичу, за трезвое поведение "
    "пожалованному мне в дядьки. Под его надзором на двенадцатом году "
    "выучился я русской грамоте и мог очень здраво судить о свойствах "
    "борзого кобеля."
)
READING_SOURCE = "Пушкин А.С. Капитанская дочка. Глава I «Сержант гвардии» // Собрание сочинений в 10 т. Т. 5. М.: ГИХЛ, 1960. С. 286."


READING_CRITERIA = [
    ("Темп чтения в пределах 110–140 слов/мин", 5),
    ("Чёткость дикции", 5),
    ("Паузы и логические ударения", 5),
    ("Интонационная выразительность", 5),
]
ANALYSIS_CRITERIA = [
    ("Верное определение способов убеждения", 5),
    ("Точность цитат и указание источника выступления", 5),
    ("Использование терминов курса", 5),
    ("Логичность и грамотность изложения", 5),
]
ANALYSIS_TASK = (
    "Выберите публичное выступление – запись или стенограмму. Найдите "
    "в нём примеры обращения к логосу, этосу и пафосу, по одному-два на "
    "каждый способ убеждения. Для каждого примера приведите цитату и "
    "объясните выбор, опираясь на лекцию по теории аргументации."
)


# Создаёт тип задания и его критерии без дублей при повторном запуске
def make_task_type(title, needs_file, needs_tempo, criteria):
    task_type, _ = TaskType.objects.update_or_create(
        title=title,
        defaults={"needs_file": needs_file, "needs_tempo": needs_tempo},
    )
    for position, (name, max_score) in enumerate(criteria, start=1):
        Criterion.objects.update_or_create(
            task_type=task_type,
            title=name,
            defaults={"max_score": max_score, "position": position},
        )
    return task_type


# Команда manage.py seed_practice
class Command(BaseCommand):
    help = "Создаёт типы заданий, критерии и два практических задания"

    @transaction.atomic
    def handle(self, *args, **options):
        topics = list(Topic.objects.order_by("position", "id")[:2])
        if len(topics) < 2:
            raise CommandError("Сначала выполните seed_course.")
        reading = make_task_type(
            "Чтение вслух с замером темпа", True, True, READING_CRITERIA,
        )
        analysis = make_task_type(
            "Письменный риторический анализ",
            False,
            False,
            ANALYSIS_CRITERIA,
        )
        Assignment.objects.update_or_create(
            topic=topics[0],
            title="Чтение фрагмента прозы вслух",
            defaults={
                "task_type": reading,
                "description": (
                    "Замерьте темп на тренажёре, затем запишите чтение "
                    "на диктофон и прикрепите файл (mp3, m4a, wav или ogg)."
                ),
                "reading_text": READING_TEXT,
                "reading_source": READING_SOURCE,
                "position": 1,
            },
        )
        Assignment.objects.update_or_create(
            topic=topics[1],
            title="Риторический анализ выступления",
            defaults={
                "task_type": analysis,
                "description": ANALYSIS_TASK,
                "position": 1,
            },
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Создано: 2 типа заданий, 8 критериев, 2 задания."
            )
        )
