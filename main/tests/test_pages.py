from io import StringIO

from django.core.management import call_command
import shutil
import tempfile

from django.test import TestCase, override_settings
from django.urls import reverse

from services.models import Service


TMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class PagesTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", "--offline", stdout=StringIO())

    def test_public_pages_ok(self):
        urls = [
            reverse("main:index"), reverse("services:list"), reverse("portfolio:gallery"),
            reverse("contacts:page"), reverse("orders:create"), reverse("main:privacy"),
            reverse("main:prices"), reverse("main:equipment"), reverse("main:process"), reverse("main:faq"),
            "/robots.txt", "/sitemap.xml",
        ]
        urls += [s.get_absolute_url() for s in Service.objects.all()]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_home_has_key_content(self):
        html = self.client.get("/").content.decode()
        for text in ["ТОЧНОСТЬ КАЖДОГО РАСПИЛА", "Рассчитать стоимость", "wa.me/", "og:image",
                     "application/ld+json", "Отправить заявку", "ВАШ ПРОЕКТ НАЧИНАЕТСЯ С ТОЧНОГО РАСПИЛА"]:
            self.assertIn(text, html)

    def test_inactive_service_hidden(self):
        s = Service.objects.first()
        s.is_active = False
        s.save()
        self.assertEqual(self.client.get(s.get_absolute_url()).status_code, 404)

    def test_service_preselect(self):
        resp = self.client.get("/?service=raspil-mdf")
        self.assertContains(resp, 'value="raspil-mdf"')

    def test_404(self):
        self.assertEqual(self.client.get("/net-takoj-stranicy/").status_code, 404)


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class LanguageTests(TestCase):
    """Сайт на трёх языках: русский без префикса, /ky/ и /en/."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", "--offline", stdout=StringIO())

    def test_language_versions_of_pages(self):
        for prefix in ("", "/ky", "/en"):
            for path in ("/", "/uslugi/", "/galereya/", "/kontakty/", "/zayavka/", "/uslugi/raspil-ldsp/",
                         "/ceny/", "/oborudovanie/", "/kak-my-rabotaem/", "/voprosy/"):
                with self.subTest(url=prefix + path):
                    self.assertEqual(self.client.get(prefix + path).status_code, 200)

    def test_home_texts_are_translated(self):
        cases = {
            "/": ("ru", "ТОЧНОСТЬ КАЖДОГО РАСПИЛА", "Рассчитать стоимость"),
            "/ky/": ("ky", "АР БИР КЕСИМДИН ТАКТЫГЫ", "Баасын эсептөө"),
            "/en/": ("en", "PRECISION IN EVERY CUT", "Get a quote"),
        }
        for url, (lang, title, button) in cases.items():
            with self.subTest(url=url):
                html = self.client.get(url).content.decode()
                self.assertIn(f'<html lang="{lang}">', html)
                self.assertIn(title, html)
                self.assertIn(button, html)

    def test_language_switcher_and_hreflang(self):
        html = self.client.get("/uslugi/").content.decode()
        self.assertIn('href="/en/uslugi/"', html)
        self.assertIn('href="/ky/uslugi/"', html)
        self.assertIn('hreflang="x-default"', html)

    def test_root_stays_russian_for_english_browser(self):
        resp = self.client.get("/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, '<html lang="ru">')

    def test_order_validation_message_in_english(self):
        resp = self.client.post("/en/zayavka/", {"name": "", "phone": ""}, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(resp.status_code, 400)
        data = resp.json()
        self.assertEqual(data["message"], "Please check the form fields.")
        self.assertIn("Please tell us your name.", data["errors"]["name"])


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class MultiPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", "--offline", stdout=StringIO())

    def test_nav_marks_current_page(self):
        html = self.client.get("/ceny/").content.decode()
        self.assertIn('href="/ceny/" aria-current="page"', html)

    def test_prices_without_values_show_explanation(self):
        resp = self.client.get("/ceny/")
        self.assertContains(resp, "От чего зависит цена")
        self.assertNotContains(resp, "price-row__ask")

    def test_prices_with_values(self):
        from main.models import PriceItem
        PriceItem.objects.filter(title_ru="Распил ЛДСП").update(price=250, price_from=True)
        self.assertContains(self.client.get("/ceny/"), "от 250 сом")
        self.assertContains(self.client.get("/en/ceny/"), "from 250 KGS")
        self.assertContains(self.client.get("/"), "250")  # блок цен на главной

    def test_faq_page_has_structured_data(self):
        self.assertContains(self.client.get("/voprosy/"), '"FAQPage"')

    def test_analytics_only_when_configured(self):
        self.assertNotContains(self.client.get("/"), "mc.yandex.ru")
        with self.settings(YANDEX_METRIKA_ID="12345"):
            self.assertContains(self.client.get("/"), "mc.yandex.ru")
