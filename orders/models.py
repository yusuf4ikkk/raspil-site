import os
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


def private_storage():
    """Хранилище для чертежей из заявок — вне публичной папки media."""
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT, base_url=None)


def order_file_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    now = timezone.now()
    return f"orders/{now:%Y/%m}/{uuid.uuid4().hex}{ext}"


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новая"
        IN_PROGRESS = "in_progress", "В работе (расчёт)"
        QUOTED = "quoted", "Стоимость сообщена"
        ACCEPTED = "accepted", "Заказ принят"
        DONE = "done", "Выполнена"
        CANCELLED = "cancelled", "Отменена"

    class Unit(models.TextChoices):
        SHEETS = "sheets", _("листов")
        PARTS = "parts", _("деталей")

    name = models.CharField("Имя", max_length=80)
    phone = models.CharField("Телефон", max_length=32)
    material = models.ForeignKey(
        "services.Material", verbose_name="Тип материала", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="orders",
    )
    service = models.ForeignKey(
        "services.Service", verbose_name="Услуга (откуда пришла заявка)",
        on_delete=models.SET_NULL, null=True, blank=True, related_name="orders",
    )
    quantity = models.PositiveIntegerField("Количество", null=True, blank=True)
    quantity_unit = models.CharField("Единица", max_length=10, choices=Unit.choices, default=Unit.SHEETS)
    comment = models.TextField("Комментарий", blank=True)
    attachment = models.FileField(
        "Чертёж / файл", upload_to=order_file_path, storage=private_storage, blank=True, max_length=255
    )
    attachment_name = models.CharField("Исходное имя файла", max_length=255, blank=True)

    status = models.CharField("Статус", max_length=20, choices=Status.choices, default=Status.NEW, db_index=True)
    manager_note = models.TextField(
        "Заметка менеджера", blank=True, help_text="Видно только в админке: расчёт, договорённости и т. п."
    )
    ip_address = models.GenericIPAddressField("IP-адрес", null=True, blank=True)
    user_agent = models.CharField("Браузер", max_length=255, blank=True)
    created_at = models.DateTimeField("Создана", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField("Изменена", auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки"

    def __str__(self):
        return f"Заявка №{self.pk} — {self.name}"

    @property
    def quantity_display(self):
        if not self.quantity:
            return _("не указано")
        return f"{self.quantity} {self.get_quantity_unit_display()}"

    def get_file_url(self):
        return reverse("orders:file", args=[self.pk]) if self.attachment else ""
