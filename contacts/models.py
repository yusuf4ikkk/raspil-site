import re
from urllib.parse import quote

from django.db import models

from main.models import SingletonModel


class ContactInfo(SingletonModel):
    phone = models.CharField(
        "Телефон", max_length=40, default="+996 700 000 000",
        help_text="В любом удобном виде, например +996 555 12-34-56. Ссылка «Позвонить» строится автоматически.",
    )
    phone_secondary = models.CharField("Дополнительный телефон", max_length=40, blank=True)
    whatsapp = models.CharField(
        "Номер WhatsApp", max_length=40, default="+996 700 000 000",
        help_text="Номер в международном формате. Все кнопки WhatsApp на сайте ведут на него.",
    )
    whatsapp_message = models.CharField(
        "Текст сообщения WhatsApp по умолчанию", max_length=300,
        default="Здравствуйте! Хочу заказать распил. Подскажите, пожалуйста, по стоимости и срокам.",
    )
    email = models.EmailField("E-mail", blank=True)
    address = models.CharField(
        "Адрес", max_length=200, default="Адрес мастерской — укажите в панели управления",
    )
    address_note = models.CharField(
        "Уточнение к адресу", max_length=200, blank=True,
        help_text="Например: «Въезд со двора, ворота №2».",
    )
    work_hours = models.TextField(
        "График работы", default="Пн–Пт: 09:00–18:00\nСб: 10:00–15:00\nВс: выходной",
        help_text="Каждая строка — отдельная строка графика.",
    )
    map_query = models.CharField(
        "Адрес или координаты для карты", max_length=200, default="Бишкек",
        help_text="Например: «Бишкек, ул. Ахунбаева, 1» или «42.8746, 74.5698».",
    )
    map_embed_url = models.URLField(
        "Своя ссылка для встраивания карты", max_length=1000, blank=True,
        help_text="Необязательно. Ссылка из «Поделиться → Встроить карту» Google Maps или конструктора Яндекс Карт "
        "(только адрес из src=\"...\"). Если пусто — карта строится по полю выше.",
    )
    telegram = models.CharField("Telegram (имя пользователя без @)", max_length=64, blank=True)
    instagram = models.CharField("Instagram (имя пользователя без @)", max_length=64, blank=True)

    class Meta:
        verbose_name = "Контактная информация"
        verbose_name_plural = "Контактная информация"

    def __str__(self):
        return "Контактная информация"

    @staticmethod
    def _digits(value):
        return re.sub(r"\D", "", value or "")

    @property
    def phone_href(self):
        digits = self._digits(self.phone)
        return f"tel:+{digits}" if digits else ""

    @property
    def phone_secondary_href(self):
        digits = self._digits(self.phone_secondary)
        return f"tel:+{digits}" if digits else ""

    def whatsapp_link(self, text=None):
        digits = self._digits(self.whatsapp)
        message = text if text is not None else self.whatsapp_message
        url = f"https://wa.me/{digits}"
        if message:
            url += "?text=" + quote(message)
        return url

    @property
    def whatsapp_url(self):
        return self.whatsapp_link()

    @property
    def map_src(self):
        if self.map_embed_url:
            return self.map_embed_url
        return f"https://maps.google.com/maps?q={quote(self.map_query or self.address)}&z=15&output=embed"

    @property
    def map_link(self):
        return f"https://www.google.com/maps/search/?api=1&query={quote(self.map_query or self.address)}"

    @property
    def work_hours_lines(self):
        return [line.strip() for line in self.work_hours.splitlines() if line.strip()]
