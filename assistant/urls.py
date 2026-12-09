from django.urls import path

from . import views

app_name = "assistant"

# Страница калькулятора (внутри i18n_patterns: /kalkulyator/, /ky/kalkulyator/, ...)
urlpatterns = [
    path("", views.calculator_page, name="page"),
]
