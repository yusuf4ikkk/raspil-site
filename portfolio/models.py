from django.db import models
from django.utils.translation import gettext_lazy as _


class GalleryImage(models.Model):
    class Category(models.TextChoices):
        EQUIPMENT = "equipment", _("Оборудование")
        PROCESS = "process", _("Процесс распила")
        MATERIALS = "materials", _("Материалы")
        PARTS = "parts", _("Готовые детали")
        ORDERS = "orders", _("Выполненные заказы")

    title = models.CharField("Подпись", max_length=120)
    category = models.CharField("Категория", max_length=20, choices=Category.choices, default=Category.EQUIPMENT)
    image = models.ImageField("Фотография", upload_to="gallery/%Y/")
    alt = models.CharField("Описание фото (alt)", max_length=160, blank=True)
    is_placeholder = models.BooleanField(
        "Временное изображение", default=False,
        help_text="Отметка для себя: замените такие изображения реальными фотографиями.",
    )
    show_on_home = models.BooleanField("Показывать на главной", default=True)
    is_published = models.BooleanField("Опубликовано", default=True)
    order = models.PositiveIntegerField("Порядок", default=0, db_index=True)
    created_at = models.DateTimeField("Добавлено", auto_now_add=True)

    class Meta:
        ordering = ("order", "-created_at")
        verbose_name = "Фотография"
        verbose_name_plural = "Галерея"

    def __str__(self):
        return self.title

    @property
    def alt_text(self):
        return self.alt or self.title
