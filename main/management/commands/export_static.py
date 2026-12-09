"""Собирает статическую версию сайта (для GitHub Pages и любого хостинга без Python).

    python manage.py export_static --base raspil-site --site-url https://user.github.io

Обходит сайт по ссылкам на всех языках, сохраняет страницы в dist/<адрес>/index.html и копирует
static/ и media/. В статической версии нет формы заявки (заявки — через WhatsApp), админки
и ИИ-консультанта; калькулятор раскроя считает прямо в браузере.
"""
import re
import shutil
from pathlib import Path
from urllib.parse import urldefrag, urlsplit

from django.conf import settings
from django.core.management.base import BaseCommand
from django.test import Client, override_settings
from django.urls import set_script_prefix

SKIP = ("/admin", "/api/", "/static/", "/media/", "/robots.txt", "/sitemap.xml")
HREF_RE = re.compile(r'href="([^"]+)"')


class Command(BaseCommand):
    help = "Собирает статическую версию сайта в папку dist/"

    def add_arguments(self, parser):
        parser.add_argument("--base", default="", help="Путь сайта на хостинге, например raspil-site (для GitHub Pages проекта)")
        parser.add_argument("--site-url", default="", help="Адрес домена для canonical и Open Graph, например https://user.github.io")
        parser.add_argument("--out", default=str(settings.BASE_DIR / "dist"))

    def handle(self, *args, base, site_url, out, **options):
        base = "/" + base.strip("/") if base.strip("/") else ""
        out = Path(out)
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)

        overrides = {
            "STATIC_EXPORT": True,
            "DEBUG": False,
            "ALLOWED_HOSTS": ["testserver"],
            "FORCE_SCRIPT_NAME": base or None,
            "STATIC_URL": f"{base}/static/",
            "MEDIA_URL": f"{base}/media/",
            "STORAGES": {
                "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
            },
        }
        if site_url:
            overrides["SITE_URL"] = site_url.rstrip("/")

        try:
            self._crawl(out, base, overrides)
        finally:
            set_script_prefix("/")

        shutil.copytree(settings.BASE_DIR / "static", out / "static")
        if Path(settings.MEDIA_ROOT).exists():
            shutil.copytree(settings.MEDIA_ROOT, out / "media")
        (out / ".nojekyll").write_text("", encoding="utf-8")

    def _crawl(self, out, base, overrides):
        with override_settings(**overrides):
            client = Client()
            seen, queue = set(), ["/", "/ky/", "/en/"]
            while queue:
                path = queue.pop(0)
                if path in seen:
                    continue
                seen.add(path)
                set_script_prefix(base + "/")
                response = client.get(path)
                if response.status_code != 200 or "text/html" not in response.get("Content-Type", ""):
                    self.stdout.write(self.style.WARNING(f"  пропущено {path}: {response.status_code}"))
                    continue
                html = response.content.decode("utf-8")
                self._save(out, path, html)
                for href in HREF_RE.findall(html):
                    link = urldefrag(href.replace("&amp;", "&"))[0]
                    parts = urlsplit(link)
                    if parts.scheme or parts.netloc or not parts.path.startswith(base + "/"):
                        continue
                    local = parts.path[len(base):]
                    if local.startswith(SKIP) or not local.endswith("/"):
                        continue
                    if local not in seen:
                        queue.append(local)

            set_script_prefix(base + "/")
            missing = client.get("/stranica-ne-najdena-404/")
            (out / "404.html").write_text(missing.content.decode("utf-8"), encoding="utf-8")
            self.stdout.write(self.style.SUCCESS(f"Готово: {len(seen)} адресов, папка {out}"))

    @staticmethod
    def _save(out, path, html):
        target = out / path.strip("/") / "index.html" if path.strip("/") else out / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
