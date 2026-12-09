from django.urls import path

from . import views

app_name = "main"

urlpatterns = [
    path("", views.index, name="index"),
    path("ceny/", views.prices, name="prices"),
    path("oborudovanie/", views.equipment, name="equipment"),
    path("kak-my-rabotaem/", views.process, name="process"),
    path("voprosy/", views.faq, name="faq"),
    path("politika-konfidencialnosti/", views.privacy, name="privacy"),
]
