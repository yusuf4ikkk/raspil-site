from django.db import models
from django.templatetags.static import static
from django.urls import reverse

from main.models import OrderedModel


class Service(OrderedModel):
    title = models.CharField("Название", max_length=120)
    slug = models.SlugField(
        "Адрес страницы (латиницей)", max_length=120, unique=True,
        help_text="Например: raspil-ldsp. Используется в адресе страницы услуги.",
    )
    short_description = models.CharField("Краткое описание (для карточки)", max_length=220)
    description = models.TextField(
        "Подробное описание", blank=True,
        help_text="Показывается на странице услуги. Абзацы разделяйте пустой строкой.",
    )
    image = models.ImageField("Фотография", upload_to="services/", blank=True)
    image_alt = models.CharField("Описание фото (alt)", max_length=160, blank=True)
    seo_description = models.CharField("SEO-описание страницы", max_length=200, blank=True)

    class Meta(OrderedModel.Meta):
        verbose_name = "Услуга"
        verbose_name_plural = "Услуги"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("services:detail", args=[self.slug])

    @property
    def image_url(self):
        return self.image.url if self.image else static("img/placeholders/material-ldsp.jpg")


class Material(OrderedModel):
    """Варианты для поля «Тип материала» в форме заявки."""

    name = models.CharField("Материал", max_length=80)

    class Meta(OrderedModel.Meta):
        verbose_name = "Материал (для формы заявки)"
        verbose_name_plural = "Материалы (для формы заявки)"

    def __str__(self):
        return self.name
