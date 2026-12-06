from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Role, StudyGroup, User

# Временная регистрация моделей пользователей, ролей и учебных групп
admin.site.register(User, UserAdmin)
admin.site.register([Role, StudyGroup])
