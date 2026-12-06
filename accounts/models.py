from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.Model):
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"

    code = models.SlugField("код", max_length=20, unique=True)
    name = models.CharField("название", max_length=50)

    class Meta:
        verbose_name = "роль"
        verbose_name_plural = "роли"

    def __str__(self):
        return self.name


class StudyGroup(models.Model):
    name = models.CharField("группа", max_length=30, unique=True)
    year = models.PositiveSmallIntegerField("год набора")

    class Meta:
        verbose_name = "учебная группа"
        verbose_name_plural = "учебные группы"
        ordering = ["name"]

    def __str__(self):
        return self.name


class User(AbstractUser):
    patronymic = models.CharField("отчество", max_length=50, blank=True)
    # null нужен для createsuperuser – он не спрашивает роль
    role = models.ForeignKey(Role, on_delete=models.PROTECT, null=True,
                             blank=True, verbose_name="роль")
    # у преподавателя и администратора группы нет
    group = models.ForeignKey(StudyGroup, on_delete=models.SET_NULL,
                              null=True, blank=True,
                              related_name="students", verbose_name="группа")

    def has_role(self, code):
        return self.role is not None and self.role.code == code

    def __str__(self):
        return self.get_full_name() or self.username
