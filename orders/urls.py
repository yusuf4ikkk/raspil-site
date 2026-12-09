from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("", views.create_order, name="create"),
    path("spasibo/", views.thanks, name="thanks"),
    path("fajl/<int:pk>/", views.order_file, name="file"),
]
