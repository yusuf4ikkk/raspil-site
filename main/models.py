from django.db import models
from django.templatetags.static import static


class SingletonModel(models.Model):
    """Модель, у которой в базе всегда ровно одна запись (настройки сайта)."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):  # запись настроек удалять нельзя
        return (0, {})

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class SiteSettings(SingletonModel):
    """Тексты и изображения главной страницы, SEO-настройки."""

    # Бренд
    site_name = models.CharField("Название мастерской", max_length=80, default="Мастерская распила")
    site_tagline = models.CharField(
        "Подпись к логотипу", max_length=80, default="Раскрой листовых материалов", blank=True
    )

    # Hero
    hero_eyebrow = models.CharField(
        "Hero: надпись над заголовком",
        max_length=120,
        default="СОВРЕМЕННОЕ ОБОРУДОВАНИЕ • ПРОФЕССИОНАЛЬНЫЙ ПОДХОД",
    )
    hero_title = models.CharField("Hero: заголовок", max_length=120, default="ТОЧНОСТЬ КАЖДОГО РАСПИЛА")
    hero_subtitle = models.TextField(
        "Hero: подзаголовок",
        default="Профессиональный раскрой ЛДСП, МДФ и других листовых материалов на современном оборудовании.",
    )
    hero_image = models.ImageField(
        "Hero: фотография станка",
        upload_to="site/",
        blank=True,
        help_text="Главная фотография станка. Рекомендуется горизонтальное фото от 1600 px по ширине. "
        "Пока поле пустое, показывается временная иллюстрация.",
    )
    hero_image_alt = models.CharField(
        "Hero: описание фото (alt)", max_length=160, default="Форматно-раскроечный станок в мастерской"
    )

    # Преимущества
    advantages_title = models.CharField(
        "Преимущества: заголовок", max_length=120, default="Почему заказывают у нас"
    )

    # Оборудование
    equipment_title = models.CharField(
        "Оборудование: заголовок", max_length=120, default="ТЕХНОЛОГИИ, КОТОРЫЕ РАБОТАЮТ НА ВАШ РЕЗУЛЬТАТ"
    )
    equipment_text = models.TextField(
        "Оборудование: текст",
        default=(
            "Мы работаем на профессиональном форматно-раскроечном станке. Такое оборудование создано "
            "специально для раскроя крупноформатных листовых материалов: лист лежит на подвижной каретке "
            "и движется вдоль пильного диска по направляющим — поэтому рез получается прямым и точным.\n\n"
            "Для вас это означает ровные кромки, повторяемые размеры деталей и аккуратный результат, "
            "который удобно передавать дальше в сборку мебели."
        ),
    )
    equipment_image = models.ImageField(
        "Оборудование: фотография",
        upload_to="site/",
        blank=True,
        help_text="Если не заполнено, используется фото из блока Hero.",
    )
    equipment_image_alt = models.CharField(
        "Оборудование: описание фото (alt)", max_length=160, default="Форматно-раскроечный станок крупным планом"
    )

    # Услуги
    services_title = models.CharField("Услуги: заголовок", max_length=120, default="Что мы распиливаем")
    services_lead = models.TextField(
        "Услуги: вводный текст",
        blank=True,
        default="Раскраиваем листовые материалы для мебели по вашим размерам — от одной детали до полного комплекта.",
    )

    # Процесс
    process_title = models.CharField("Процесс: заголовок", max_length=120, default="Как мы работаем")

    # Галерея
    gallery_title = models.CharField("Галерея: заголовок", max_length=120, default="Галерея работ")
    gallery_lead = models.TextField(
        "Галерея: вводный текст",
        blank=True,
        default="Оборудование, процесс распила, материалы и готовые детали.",
    )

    # Заявка
    order_title = models.CharField("Заявка: заголовок", max_length=120, default="Рассчитать стоимость")
    order_lead = models.TextField(
        "Заявка: вводный текст",
        default=(
            "Опишите заказ и приложите чертёж или список деталей. Мы посчитаем стоимость "
            "и свяжемся с вами, чтобы согласовать детали и сроки."
        ),
    )
    order_success_text = models.TextField(
        "Заявка: текст после отправки",
        default="Спасибо! Заявка получена. Мы свяжемся с вами, как только рассчитаем стоимость.",
    )

    # FAQ
    faq_title = models.CharField("FAQ: заголовок", max_length=120, default="Частые вопросы")

    # Контакты
    contacts_title = models.CharField(
        "Контакты: заголовок", max_length=120, default="ВАШ ПРОЕКТ НАЧИНАЕТСЯ С ТОЧНОГО РАСПИЛА"
    )
    contacts_lead = models.TextField(
        "Контакты: текст",
        blank=True,
        default="Напишите нам в WhatsApp, позвоните или оставьте заявку — ответим и подскажем по вашему заказу.",
    )

    # SEO
    seo_title = models.CharField(
        "SEO: заголовок страницы (title)",
        max_length=70,
        default="Распил ЛДСП и МДФ по размерам — раскрой листовых материалов",
        help_text="До 60–70 символов.",
    )
    seo_description = models.CharField(
        "SEO: описание (meta description)",
        max_length=200,
        default=(
            "Профессиональный распил ЛДСП, МДФ и мебельных плит на форматно-раскроечном станке. "
            "Раскрой по вашим размерам. Заявка онлайн или в WhatsApp."
        ),
        help_text="До 160–200 символов.",
    )
    seo_keywords = models.CharField(
        "SEO: ключевые слова",
        max_length=255,
        blank=True,
        default="распил ЛДСП, распил МДФ, раскрой листовых материалов, распил по размерам, мебельные детали",
    )
    og_image = models.ImageField(
        "Изображение для соцсетей (Open Graph)",
        upload_to="site/",
        blank=True,
        help_text="1200×630 px. Показывается при отправке ссылки в мессенджерах и соцсетях.",
    )

    privacy_policy = models.TextField(
        "Политика конфиденциальности",
        default=(
            "Мы собираем только те данные, которые вы указываете в форме заявки: имя, номер телефона, "
            "сведения о заказе и приложенный файл.\n\n"
            "Эти данные используются исключительно для расчёта стоимости и связи с вами по заказу. "
            "Мы не передаём их третьим лицам и не используем для рассылок.\n\n"
            "Чтобы удалить свои данные, свяжитесь с нами по телефону или в WhatsApp, указанным на сайте."
        ),
    )
    footer_note = models.CharField(
        "Подвал: дополнительная строка", max_length=200, blank=True, default="Распил и раскрой листовых материалов"
    )

    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    class Meta:
        verbose_name = "Настройки сайта"
        verbose_name_plural = "Настройки сайта"

    def __str__(self):
        return "Настройки сайта"

    @property
    def hero_image_url(self):
        return self.hero_image.url if self.hero_image else static("img/machine-placeholder.svg")

    @property
    def equipment_image_url(self):
        if self.equipment_image:
            return self.equipment_image.url
        return self.hero_image_url

    @property
    def has_real_machine_photo(self):
        return bool(self.hero_image or self.equipment_image)


class OrderedModel(models.Model):
    order = models.PositiveIntegerField("Порядок", default=0, db_index=True)
    is_active = models.BooleanField("Показывать на сайте", default=True)

    class Meta:
        abstract = True
        ordering = ("order", "pk")


class Advantage(OrderedModel):
    ICON_CHOICES = [
        ("precision", "Точность (прицел)"),
        ("machine", "Оборудование (пильный диск)"),
        ("custom", "Индивидуальный подход (размеры)"),
        ("time", "Экономия времени (часы)"),
        ("layers", "Материалы (слои)"),
        ("check", "Качество (галочка)"),
    ]
    title = models.CharField("Заголовок", max_length=80)
    text = models.CharField("Текст", max_length=240)
    icon = models.CharField("Иконка", max_length=20, choices=ICON_CHOICES, default="check")

    class Meta(OrderedModel.Meta):
        verbose_name = "Преимущество"
        verbose_name_plural = "Преимущества"

    def __str__(self):
        return self.title


class EquipmentFeature(OrderedModel):
    title = models.CharField("Заголовок", max_length=80)
    text = models.CharField("Текст", max_length=240)

    class Meta(OrderedModel.Meta):
        verbose_name = "Пункт про оборудование"
        verbose_name_plural = "Оборудование: пункты"

    def __str__(self):
        return self.title


class ProcessStep(OrderedModel):
    title = models.CharField("Заголовок шага", max_length=120)
    text = models.CharField("Пояснение", max_length=240, blank=True)

    class Meta(OrderedModel.Meta):
        verbose_name = "Шаг работы"
        verbose_name_plural = "Как мы работаем: шаги"

    def __str__(self):
        return self.title


class FAQ(OrderedModel):
    question = models.CharField("Вопрос", max_length=200)
    answer = models.TextField("Ответ")

    class Meta(OrderedModel.Meta):
        verbose_name = "Вопрос FAQ"
        verbose_name_plural = "FAQ: вопросы и ответы"

    def __str__(self):
        return self.question


class PriceItem(OrderedModel):
    """Строка прайса на странице «Цены». Пустая цена показывается как «по запросу»."""

    title = models.CharField("Услуга", max_length=120, help_text="Например: «Распил ЛДСП 16 мм».")
    unit = models.CharField("Единица", max_length=40, blank=True, default="за лист",
                            help_text="Например: «за лист», «за погонный метр», «за рез».")
    price = models.PositiveIntegerField("Цена, сом", null=True, blank=True,
                                        help_text="Оставьте пустым — на сайте будет «по запросу».")
    price_from = models.BooleanField("Цена «от»", default=False, help_text="Показывать как «от 250 сом».")
    note = models.CharField("Примечание", max_length=200, blank=True)

    class Meta(OrderedModel.Meta):
        verbose_name = "Строка прайса"
        verbose_name_plural = "Цены"

    def __str__(self):
        return self.title
