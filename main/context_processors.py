from django.conf import settings
from django.urls import translate_url
from django.utils.translation import get_language

from contacts.models import ContactInfo
from services.models import Service

from assistant.ai import sheet_formats

from .models import SiteSettings

OG_LOCALES = {"ru": "ru_RU", "ky": "ky_KG", "en": "en_US"}
SHORT_NAMES = {"ru": "RU", "ky": "KG", "en": "EN"}


def site_context(request):
    """Общие данные для всех страниц: настройки, контакты, меню услуг, SEO-адреса, языки."""
    current = get_language() or settings.LANGUAGE_CODE
    path = request.get_full_path()
    languages = []
    for code, name in settings.LANGUAGES:
        url = translate_url(path, code)
        languages.append({
            "code": code,
            "name": name,
            "short": SHORT_NAMES.get(code, code.upper()),
            "url": url,
            "abs_url": settings.SITE_URL + url.split("?")[0],
            "active": code == current,
        })
    return {
        "site": SiteSettings.load(),
        "contacts": ContactInfo.load(),
        "footer_services": Service.objects.filter(is_active=True)[:6],
        "SITE_URL": settings.SITE_URL,
        "canonical_url": settings.SITE_URL + request.path,
        "language_links": languages,
        "default_language_url": next((lang["abs_url"] for lang in languages if lang["code"] == settings.LANGUAGE_CODE), ""),
        "og_locale": OG_LOCALES.get(current, "ru_RU"),
        "YANDEX_METRIKA_ID": settings.YANDEX_METRIKA_ID,
        "GA_MEASUREMENT_ID": settings.GA_MEASUREMENT_ID,
        "assistant_enabled": settings.ASSISTANT_ENABLED and not settings.STATIC_EXPORT,
        "STATIC_EXPORT": settings.STATIC_EXPORT,
        "sheet_formats": sheet_formats(),
        "CUTTING_KERF_MM": settings.CUTTING_KERF_MM,
        "CUTTING_TRIM_MM": settings.CUTTING_TRIM_MM,
    }
