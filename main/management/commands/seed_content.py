"""
Начальное наполнение сайта: преимущества, шаги, услуги, материалы, FAQ,
фотографии для первого экрана, услуг и галереи.

    python manage.py seed_content            # скачивает реальные фото с Pexels
    python manage.py seed_content --offline  # без интернета: временные иллюстрации

Команду можно запускать повторно: существующие записи не дублируются,
а временные иллюстрации заменяются фотографиями, когда появляется интернет.
Ваши собственные загруженные фото команда никогда не трогает.

Фотографии — с сайта Pexels (pexels.com), лицензия Pexels License:
бесплатно для коммерческого использования, указание автора не требуется.
Это временные стоковые снимки — замените их своими фото в админке.
"""
import io
import ssl
import urllib.request
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import translation

from contacts.models import ContactInfo
from PIL import Image

from main.models import FAQ, Advantage, EquipmentFeature, PriceItem, ProcessStep, SiteSettings
from main.seed_translations import TRANSLATIONS
from portfolio.models import GalleryImage
from services.models import Material, Service

PLACEHOLDERS = Path(settings.BASE_DIR) / "static" / "img" / "placeholders"


def pexels(photo_id):
    return (f"https://images.pexels.com/photos/{photo_id}/pexels-photo-{photo_id}.jpeg"
            "?auto=compress&cs=tinysrgb&w=1920")


# Реальные фотографии (Pexels). Ключ — понятное имя файла.
PHOTOS = {
    # Форматно-раскроечный станок в мастерской — фото: Pew Nguyen
    "stanok": pexels(37162555),
    # Мастерская с форматно-раскроечным станком — фото: Pew Nguyen
    "masterskaya": pexels(37145330),
    # Образцы ламинированных декоров — фото: Capped X
    "ldsp-dekory": pexels(9467701),
    # Стопка листовых материалов — фото: cottonbro studio
    "listy-stopka": pexels(5089122),
    # Плиты, стоящие на ребре — фото: cottonbro studio
    "plity-rebro": pexels(7479035),
    # Распил заготовки на станке — фото: Tima Miroshnichenko
    "raspil-zagotovki": pexels(6791548),
    # Пильный диск крупным планом — фото: cottonbro studio
    "pilnyj-disk": pexels(7492589),
    # Распил доски, опилки — Pexels
    "raspil-doski": pexels(4491849),
}

ADVANTAGES = [
    ("Высокая точность", "Аккуратный раскрой по заданным размерам.", "precision"),
    ("Современное оборудование", "Работа на профессиональном форматно-раскроечном станке.", "machine"),
    ("Индивидуальный подход", "Выполнение заказов по параметрам клиента.", "custom"),
    ("Экономия времени", "Помощь в подготовке деталей для мебельного производства.", "time"),
]

EQUIPMENT = [
    ("Прямой рез по всей длине",
     "Лист перемещается на подвижной каретке, поэтому линия реза остаётся ровной от края до края."),
    ("Раскрой крупных листов",
     "Форматно-раскроечный станок создан для работы с полноформатными листовыми материалами."),
    ("Одинаковые детали в серии",
     "Упоры и линейки станка позволяют повторять один и тот же размер для нескольких деталей."),
    ("Аккуратный край детали",
     "Профессиональный пильный узел и стабильная подача листа дают чистый, ровный рез."),
]

STEPS = [
    ("Вы отправляете размеры или чертёж", "Через форму на сайте, в WhatsApp или по телефону."),
    ("Мы уточняем детали заказа", "Материал, толщину, количество деталей и ваши пожелания."),
    ("Согласовываем стоимость и сроки", "Называем цену и срок готовности до начала работы."),
    ("Выполняем распил", "Раскраиваем материал на станке строго по вашим размерам."),
    ("Вы получаете готовые детали", "Детали готовы к сборке мебели или дальнейшему производству."),
]

SERVICES = [
    {
        "title": "Распил ЛДСП",
        "slug": "raspil-ldsp",
        "photo": "ldsp-dekory", "image": "material-ldsp.jpg",
        "short": "Раскрой ламинированных плит на детали по вашим размерам — для корпусной мебели, шкафов и кухонь.",
        "description": (
            "ЛДСП — основной материал для корпусной мебели. Мы распиливаем листы на детали "
            "по размерам из вашего чертежа или списка.\n\n"
            "Раскрой выполняется на форматно-раскроечном станке: лист движется на каретке, "
            "а рез получается прямым по всей длине детали.\n\n"
            "Пришлите список деталей с размерами и количеством — мы рассчитаем стоимость и сроки."
        ),
    },
    {
        "title": "Распил МДФ",
        "slug": "raspil-mdf",
        "photo": "listy-stopka", "image": "material-mdf.jpg",
        "short": "Точный раскрой листов МДФ для фасадов, задних стенок, полок и других мебельных деталей.",
        "description": (
            "МДФ используют для фасадов, панелей, полок и задних стенок мебели. "
            "Мы раскраиваем листы МДФ по заданным размерам.\n\n"
            "Укажите в заявке толщину листа, количество и размеры деталей — "
            "или приложите чертёж, и мы свяжемся с вами для уточнения деталей."
        ),
    },
    {
        "title": "Раскрой мебельных плит",
        "slug": "raskroj-mebelnyh-plit",
        "photo": "plity-rebro", "image": "material-board.jpg",
        "short": "Распил мебельных плит на заготовки нужного формата для столешниц, полок и корпусов.",
        "description": (
            "Распиливаем мебельные плиты на заготовки нужного размера: для столешниц, "
            "полок, корпусов и других элементов мебели.\n\n"
            "Опишите задачу в заявке или пришлите эскиз — подскажем, как удобнее разложить детали на плите."
        ),
    },
    {
        "title": "Индивидуальный раскрой",
        "slug": "individualnyj-raskroj",
        "photo": "raspil-zagotovki", "image": "material-custom.jpg",
        "short": "Раскрой листовых материалов по вашей карте или списку деталей — от одной детали до комплекта.",
        "description": (
            "Нужны детали нестандартных размеров или полный комплект для изделия? "
            "Выполним раскрой листовых материалов по вашим параметрам.\n\n"
            "Подойдёт готовая карта раскроя, чертёж, таблица или даже фото эскиза от руки. "
            "Мы уточним всё, что нужно, и согласуем стоимость до начала работы."
        ),
    },
]

# Строки прайса — без цен: цены заполняет владелец в админке («Содержимое сайта → Цены»).
PRICES = [
    ("Распил ЛДСП", "за лист"),
    ("Распил МДФ", "за лист"),
    ("Раскрой мебельных плит", "за лист"),
    ("Индивидуальный раскрой", "за заказ"),
]

MATERIALS = ["ЛДСП", "МДФ", "Мебельная плита", "Другой листовой материал"]

FAQS = [
    ("Какие материалы вы распиливаете?",
     "ЛДСП, МДФ, мебельные плиты и другие листовые материалы. Если сомневаетесь, подойдёт ли ваш "
     "материал, напишите нам — подскажем."),
    ("Можно ли заказать распил по своим размерам?",
     "Да. Раскрой выполняется по размерам клиента — от одной детали до комплекта для целого изделия."),
    ("Нужно ли предоставлять чертёж?",
     "Чертёж удобен, но не обязателен. Достаточно списка деталей с размерами и количеством: "
     "таблицей, текстом или фотографией эскиза от руки."),
    ("Как рассчитывается стоимость?",
     "Стоимость зависит от материала, количества листов и деталей и сложности раскроя. "
     "Отправьте заявку — мы рассчитаем цену и сообщим её до начала работы."),
    ("Сколько времени занимает выполнение заказа?",
     "Срок зависит от объёма заказа и текущей загрузки мастерской. Точный срок мы называем "
     "вместе со стоимостью."),
]

# (подпись, категория, ключ фото, запасная иллюстрация)
GALLERY = [
    ("Форматно-раскроечный станок", "equipment", "stanok", "gallery-machine.jpg"),
    ("Пильный диск", "process", "pilnyj-disk", "gallery-blade.jpg"),
    ("Образцы декоров ЛДСП", "materials", "ldsp-dekory", "gallery-laminate.jpg"),
    ("Распил заготовки", "process", "raspil-zagotovki", "gallery-cutmap-white.jpg"),
    ("Мастерская", "equipment", "masterskaya", "gallery-ldsp-stack.jpg"),
    ("Листовые материалы", "materials", "listy-stopka", "material-mdf.jpg"),
    ("Плиты для раскроя", "materials", "plity-rebro", "material-board.jpg"),
    ("Процесс распила", "process", "raspil-doski", "material-custom.jpg"),
]


class Command(BaseCommand):
    help = "Заполняет сайт начальными текстами, услугами, FAQ и фотографиями."

    def add_arguments(self, parser):
        parser.add_argument("--offline", action="store_true",
                            help="Не скачивать фото, использовать временные иллюстрации.")

    def handle(self, *args, **options):
        # Все начальные тексты — русские; переводы заполняются отдельно ниже.
        with translation.override("ru"):
            self._handle(*args, **options)

    def _handle(self, *args, **options):
        self.offline = options["offline"]
        self.cache = {}
        self.failed = False
        site = SiteSettings.load()
        ContactInfo.load()
        created = 0

        if not Advantage.objects.exists():
            for i, (title, text, icon) in enumerate(ADVANTAGES):
                Advantage.objects.create(title=title, text=text, icon=icon, order=i)
                created += 1

        if not EquipmentFeature.objects.exists():
            for i, (title, text) in enumerate(EQUIPMENT):
                EquipmentFeature.objects.create(title=title, text=text, order=i)
                created += 1

        if not ProcessStep.objects.exists():
            for i, (title, text) in enumerate(STEPS):
                ProcessStep.objects.create(title=title, text=text, order=i)
                created += 1

        # Фото станка для первого экрана и блока «Оборудование»
        if not site.hero_image:
            data = self._download("stanok")
            if data:
                site.hero_image.save("stanok.jpg", ContentFile(data), save=False)
        if not site.equipment_image:
            data = self._download("masterskaya")
            if data:
                site.equipment_image.save("masterskaya.jpg", ContentFile(data), save=False)
        site.save()

        for i, item in enumerate(SERVICES):
            service, is_new = Service.objects.get_or_create(
                slug=item["slug"],
                defaults={
                    "title": item["title"], "short_description": item["short"],
                    "description": item["description"], "order": i, "image_alt": item["title"],
                },
            )
            created += int(is_new)
            if self._replaceable(service.image):
                if self._set_image(service.image, item["photo"], item["image"]):
                    service.save()

        if not PriceItem.objects.exists():
            for i, (title, unit) in enumerate(PRICES):
                PriceItem.objects.create(title=title, unit=unit, order=i)
                created += 1

        for i, name in enumerate(MATERIALS):
            _, is_new = Material.objects.get_or_create(name=name, defaults={"order": i})
            created += int(is_new)

        if not FAQ.objects.exists():
            for i, (q, a) in enumerate(FAQS):
                FAQ.objects.create(question=q, answer=a, order=i)
                created += 1

        if not GalleryImage.objects.exists():
            for i, (title, category, photo, fallback) in enumerate(GALLERY):
                item = GalleryImage(title=title, category=category, order=i, is_placeholder=True, alt=title)
                self._set_image(item.image, photo, fallback)
                item.save()
                created += 1
        else:
            # Повторный запуск: меняем оставшиеся иллюстрации на фотографии
            by_title = {g[0]: g for g in GALLERY}
            for item in GalleryImage.objects.filter(is_placeholder=True):
                spec = by_title.get(item.title)
                if spec and self._replaceable(item.image) and self._download(spec[2]):
                    self._set_image(item.image, spec[2], spec[3])
                    item.save()

        translated = self._fill_translations()

        self.stdout.write(self.style.SUCCESS(
            f"Готово. Создано записей: {created}. Заполнено переводов (KY/EN): {translated}."
        ))
        if self.failed:
            self.stdout.write(self.style.WARNING(
                "Часть фотографий скачать не удалось — вместо них поставлены временные иллюстрации. "
                "Проверьте интернет и запустите команду ещё раз: иллюстрации заменятся фотографиями."
            ))

    # --- вспомогательные методы -------------------------------------------

    @staticmethod
    def _fill_translations():
        """Заполняет пустые кыргызские и английские версии начальных текстов.

        Трогаем только поля, где русский текст совпадает с исходным текстом из seed_content:
        ваши собственные тексты и уже введённые переводы не меняются.
        """
        from modeltranslation.translator import translator

        count = 0
        for model in translator.get_registered_models(abstract=False):
            fields = translator.get_options_for_model(model).get_field_names()
            for obj in model.objects.all():
                changed = []
                for field in fields:
                    ru = getattr(obj, f"{field}_ru", None) or ""
                    pair = TRANSLATIONS.get(ru.replace("\r\n", "\n"))
                    if not pair:
                        continue
                    for lang, value in zip(("ky", "en"), pair):
                        attr = f"{field}_{lang}"
                        current = getattr(obj, attr, None) or ""
                        # Пусто или скопированный русский текст по умолчанию — значит, перевода ещё нет
                        if not current or current == ru:
                            setattr(obj, attr, value)
                            changed.append(attr)
                if changed:
                    model.objects.filter(pk=obj.pk).update(**{a: getattr(obj, a) for a in changed})
                    count += len(changed)
        return count

    @staticmethod
    def _replaceable(field):
        """Пустое поле или наша временная иллюстрация — можно заменить. Свои фото не трогаем."""
        return not field or "illustration-" in field.name

    def _set_image(self, field, photo_key, fallback):
        data = self._download(photo_key)
        if data:
            old = field.name if field and "illustration-" in field.name else None
            field.save(f"{photo_key}.jpg", ContentFile(data), save=False)
            if old and field.storage.exists(old):
                field.storage.delete(old)  # убираем заменённую иллюстрацию
            return True
        if field and "illustration-" in field.name:
            return False  # иллюстрация уже стоит
        with (PLACEHOLDERS / fallback).open("rb") as fh:
            field.save(f"illustration-{fallback}", File(fh), save=False)
        return True

    def _download(self, key):
        if self.offline:
            return None
        if key in self.cache:
            return self.cache[key]
        url = PHOTOS[key]
        self.stdout.write(f"  Скачиваю фото «{key}»…")
        data = None
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                              "(KHTML, like Gecko) Chrome/130.0 Safari/537.36",
                "Accept": "image/avif,image/webp,image/jpeg,*/*",
            })
            try:
                resp = urllib.request.urlopen(req, timeout=30)
            except urllib.error.URLError as exc:
                if isinstance(getattr(exc, "reason", None), ssl.SSLError):
                    # На некоторых установках Python нет корневых сертификатов
                    resp = urllib.request.urlopen(req, timeout=30, context=ssl._create_unverified_context())
                else:
                    raise
            raw = resp.read()
            data = self._optimize(raw)
        except Exception as exc:  # noqa: BLE001
            self.failed = True
            self.stdout.write(self.style.WARNING(f"    не удалось: {exc}"))
        self.cache[key] = data
        return data

    @staticmethod
    def _optimize(raw):
        """Проверяем, что это картинка, и сжимаем до ширины 1920 px."""
        with Image.open(io.BytesIO(raw)) as img:
            img = img.convert("RGB")
            if img.width > 1920:
                img = img.resize((1920, round(img.height * 1920 / img.width)), Image.LANCZOS)
            out = io.BytesIO()
            img.save(out, "JPEG", quality=84, optimize=True, progressive=True)
            return out.getvalue()
