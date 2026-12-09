import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from orders.models import Order
from services.models import Material

TMP = tempfile.mkdtemp()
AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest", "HTTP_ACCEPT": "application/json"}


def png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "white").save(buf, "PNG")
    return buf.getvalue()


@override_settings(PRIVATE_MEDIA_ROOT=TMP, ORDER_RATE_LIMIT=3, ORDER_NOTIFY_EMAILS=["owner@example.com"])
class OrderTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.material = Material.objects.create(name="ЛДСП")
        self.url = reverse("orders:create")

    def data(self, **extra):
        d = {"name": "Азамат", "phone": "+996 555 12-34-56", "material": self.material.pk,
             "quantity": "12", "quantity_unit": "sheets", "comment": "10 деталей 600×400", "consent": "on"}
        d.update(extra)
        return d

    def test_ajax_order_saved_with_file(self):
        f = SimpleUploadedFile("chertezh.pdf", b"%PDF-1.4 test", content_type="application/pdf")
        resp = self.client.post(self.url, {**self.data(), "attachment": f}, **AJAX)
        self.assertEqual(resp.status_code, 200, resp.content)
        body = resp.json()
        self.assertTrue(body["ok"])
        self.assertIn("wa.me/", body["whatsapp_url"])
        order = Order.objects.get()
        self.assertEqual(order.name, "Азамат")
        self.assertEqual(order.attachment_name, "chertezh.pdf")
        self.assertTrue(order.attachment.storage.exists(order.attachment.name))
        self.assertNotIn("chertezh", order.attachment.name)  # имя файла заменено на случайное

    def test_email_notification(self):
        from django.core import mail
        self.client.post(self.url, self.data(), **AJAX)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Азамат", mail.outbox[0].body)

    def test_regular_post_redirects_to_thanks(self):
        resp = self.client.post(self.url, self.data())
        self.assertRedirects(resp, reverse("orders:thanks"))
        self.assertContains(self.client.get(reverse("orders:thanks")), "Заявка отправлена")

    def test_validation_errors(self):
        resp = self.client.post(self.url, self.data(name="1", phone="abc", consent="", material=""), **AJAX)
        self.assertEqual(resp.status_code, 400)
        errors = resp.json()["errors"]
        for field in ("name", "phone", "consent", "material"):
            self.assertIn(field, errors)
        self.assertEqual(Order.objects.count(), 0)

    def test_quantity_bounds(self):
        resp = self.client.post(self.url, self.data(quantity="0"), **AJAX)
        self.assertIn("quantity", resp.json()["errors"])

    def test_rejects_bad_extension(self):
        f = SimpleUploadedFile("virus.exe", b"MZ....", content_type="application/octet-stream")
        resp = self.client.post(self.url, {**self.data(), "attachment": f}, **AJAX)
        self.assertIn("attachment", resp.json()["errors"])

    def test_rejects_fake_pdf(self):
        f = SimpleUploadedFile("fake.pdf", b"not a pdf", content_type="application/pdf")
        resp = self.client.post(self.url, {**self.data(), "attachment": f}, **AJAX)
        self.assertIn("attachment", resp.json()["errors"])

    def test_accepts_real_image(self):
        f = SimpleUploadedFile("photo.png", png_bytes(), content_type="image/png")
        resp = self.client.post(self.url, {**self.data(), "attachment": f}, **AJAX)
        self.assertEqual(resp.status_code, 200, resp.content)

    @override_settings(ORDER_FILE_MAX_MB=0)
    def test_rejects_big_file(self):
        f = SimpleUploadedFile("big.pdf", b"%PDF-" + b"0" * 2048, content_type="application/pdf")
        resp = self.client.post(self.url, {**self.data(), "attachment": f}, **AJAX)
        self.assertIn("attachment", resp.json()["errors"])

    def test_honeypot(self):
        resp = self.client.post(self.url, self.data(website="http://spam"), **AJAX)
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_rate_limit(self):
        for _ in range(3):
            self.assertEqual(self.client.post(self.url, self.data(), **AJAX).status_code, 200)
        self.assertEqual(self.client.post(self.url, self.data(), **AJAX).status_code, 429)
        self.assertEqual(Order.objects.count(), 3)

    def test_file_download_only_for_staff(self):
        f = SimpleUploadedFile("c.pdf", b"%PDF-1.4", content_type="application/pdf")
        self.client.post(self.url, {**self.data(), "attachment": f}, **AJAX)
        order = Order.objects.get()
        file_url = reverse("orders:file", args=[order.pk])
        self.assertEqual(self.client.get(file_url).status_code, 302)  # на вход в админку
        admin = get_user_model().objects.create_superuser("admin", "a@a.kg", "pass12345")
        self.client.force_login(admin)
        resp = self.client.get(file_url)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("attachment", resp["Content-Disposition"])

    def test_file_deleted_with_order(self):
        f = SimpleUploadedFile("c.pdf", b"%PDF-1.4", content_type="application/pdf")
        self.client.post(self.url, {**self.data(), "attachment": f}, **AJAX)
        order = Order.objects.get()
        storage, name = order.attachment.storage, order.attachment.name
        Order.objects.all().delete()
        self.assertFalse(storage.exists(name))

    def test_admin_pages(self):
        admin = get_user_model().objects.create_superuser("admin", "a@a.kg", "pass12345")
        self.client.force_login(admin)
        self.client.post(self.url, self.data(), **AJAX)
        for url in ["/admin/", "/admin/orders/order/", f"/admin/orders/order/{Order.objects.get().pk}/change/",
                    "/admin/main/sitesettings/", "/admin/contacts/contactinfo/", "/admin/services/service/",
                    "/admin/portfolio/galleryimage/", "/admin/main/faq/", "/admin/main/advantage/"]:
            with self.subTest(url=url):
                resp = self.client.get(url, follow=True)
                self.assertEqual(resp.status_code, 200)
