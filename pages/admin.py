from django.contrib import admin

from .models import FaqItem, Feedback, News, Term

# Временная регистрация публичных разделов и обращений
admin.site.register([News, Term, FaqItem, Feedback])
