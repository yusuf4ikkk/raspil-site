from django.urls import path

from . import views

app_name = "assistant_api"

urlpatterns = [
    path("calc/", views.calc_api, name="calc"),
    path("chat/", views.chat_api, name="chat"),
]
