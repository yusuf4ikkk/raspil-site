import json

from django import template
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

_ICONS = {
    "whatsapp": '<path d="M12 2.2A9.8 9.8 0 0 0 3.6 17l-1.3 4.8 4.9-1.3A9.8 9.8 0 1 0 12 2.2Zm0 17.9a8.1 8.1 0 0 1-4.1-1.1l-.3-.2-2.9.8.8-2.8-.2-.3A8.1 8.1 0 1 1 12 20.1Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.8 11.9 11.9 0 0 0 4.6 4c1.7.7 2.4.8 3.2.7.5-.1 1.5-.6 1.8-1.2.2-.6.2-1.1.1-1.2l-.4-.2Z" fill="currentColor" stroke="none"/>',
    "phone": '<path d="M21 16.5v3a2 2 0 0 1-2.2 2A19.8 19.8 0 0 1 2.5 5.2 2 2 0 0 1 4.5 3h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8.4 10.8a16 16 0 0 0 4.8 4.8l1.3-1.3a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2Z"/>',
    "arrow-right": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "arrow-up-right": '<path d="M7 17 17 7M8 7h9v9"/>',
    "arrow-down": '<path d="M12 5v14M6 13l6 6 6-6"/>',
    "menu": '<path d="M4 8h16M4 16h16"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    "upload": '<path d="M12 16V4M7 9l5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/>',
    "file": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8Z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "pin": '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21Z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "chevron-left": '<path d="m15 6-6 6 6 6"/>',
    "chevron-right": '<path d="m9 6 6 6-6 6"/>',
    "telegram": '<path d="m21.5 4.5-3 15.3c-.2 1-.8 1.3-1.7.8l-4.6-3.4-2.2 2.1c-.2.2-.5.4-1 .4l.4-4.7 8.5-7.7c.4-.3-.1-.5-.6-.2L6.8 13.8 2.3 12.4c-1-.3-1-1 .2-1.5L20.2 4c.8-.3 1.6.2 1.3.5Z" fill="currentColor" stroke="none"/>',
    "instagram": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/>',
    "precision": '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 1v4M12 19v4M1 12h4M19 12h4"/>',
    "machine": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="2.5"/><path d="M12 3.5 13.5 1M20.5 12l2.5 1.5M12 20.5 10.5 23M3.5 12 1 10.5M18 6l2-2M18 18l2 2M6 18l-2 2M6 6 4 4"/>',
    "custom": '<path d="M3 21V3h18"/><path d="M7 17h10V7"/><path d="M3 9h3M3 15h3M9 21v-3M15 21v-3"/>',
    "time": '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2.5M9 2h6M12 2v3"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 13 9 5 9-5"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="m21 16-5-5-9 9"/>',
    "grid": '<rect x="3" y="4" width="18" height="16" rx="1"/><path d="M3 12h11M14 4v16M14 9h7"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4Z"/><path d="M8 9.5h8M8 12.5h5"/>',
    "grain": '<path d="M4 6c3-2 5 2 8 0s5 2 8 0M4 12c3-2 5 2 8 0s5 2 8 0M4 18c3-2 5 2 8 0s5 2 8 0"/>',
    "arrow-up": '<path d="M12 19V5M6 11l6-6 6 6"/>',
    "ruler": '<path d="M3 17 17 3l4 4L7 21Z"/><path d="m7 13 2 2M10 10l2 2M13 7l2 2"/>',
    "shield": '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z"/><path d="m9 12 2 2 4-4"/>',
}


@register.simple_tag
def icon(name, size=20, cls=""):
    body = _ICONS.get(name, _ICONS["arrow-right"])
    return mark_safe(
        f'<svg class="icon {cls}" width="{int(size)}" height="{int(size)}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true" focusable="false">{body}</svg>'
    )


@register.filter
def paragraphs(text):
    """Разбивает текст на абзацы <p> по пустым строкам, одиночные переносы — <br>."""
    from django.utils.html import escape, linebreaks

    return mark_safe(linebreaks(escape(text or "")))


@register.simple_tag(takes_context=True)
def absolute(context, url):
    if not url:
        return ""
    if url.startswith("http"):
        return url
    return context.get("SITE_URL", "") + url


@register.simple_tag(takes_context=True)
def local_business_jsonld(context):
    site = context["site"]
    contacts = context["contacts"]
    base = context.get("SITE_URL", "")
    image = site.og_image.url if site.og_image else static("img/og-default.jpg")
    data = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": site.site_name,
        "description": site.seo_description,
        "url": base + "/",
        "image": base + image,
        "telephone": contacts.phone,
        "address": {"@type": "PostalAddress", "streetAddress": contacts.address},
        "openingHours": contacts.work_hours_lines,
    }
    if contacts.email:
        data["email"] = contacts.email
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
    return format_html('<script type="application/ld+json">{}</script>', mark_safe(payload))


@register.simple_tag
def js_messages():
    """Переведённые строки для main.js (проверка формы, меню, загрузка файла)."""
    from django.utils.html import json_script
    from django.utils.translation import gettext as _

    messages = {
        "nameRequired": _("Укажите, как к вам обращаться."),
        "nameLetters": _("Имя должно содержать хотя бы две буквы."),
        "phoneRequired": _("Укажите номер телефона для связи."),
        "phoneInvalid": _("Проверьте номер телефона: в нём должно быть от 9 до 15 цифр."),
        "materialRequired": _("Выберите тип материала."),
        "qtyInvalid": _("Укажите количество от 1 до 100 000."),
        "consentRequired": _("Нужно согласие на обработку данных, чтобы мы могли связаться с вами."),
        "fileTooBig": _("Файл слишком большой. Максимальный размер — %(mb)s МБ."),
        "sessionExpired": _("Сессия устарела. Обновите страницу и отправьте заявку ещё раз."),
        "sendFailed": _("Не удалось отправить заявку. Попробуйте ещё раз или напишите нам в WhatsApp."),
        "noConnection": _("Нет связи с сервером. Проверьте интернет или напишите нам в WhatsApp."),
        "menuOpen": _("Открыть меню"),
        "menuClose": _("Закрыть меню"),
        "replaceFile": _("нажмите, чтобы заменить"),
        "mb": _("МБ"),
        "kb": _("КБ"),
        "numberSign": _("№"),
    }
    return json_script(messages, "i18n-messages")


@register.simple_tag
def assistant_messages():
    """Переведённые строки для калькулятора и ИИ-консультанта (assistant.js)."""
    from django.utils.html import json_script
    from django.utils.translation import gettext as _

    messages = {
        "sheets": [_("лист"), _("листа"), _("листов")],
        "sheetsNeeded": _("Нужно листов"),
        "sheet": _("Лист"),
        "format": _("формат"),
        "utilization": _("Использование материала"),
        "cuts": _("Длина резов"),
        "edge": _("Кромка"),
        "parts": _("Деталей"),
        "m": _("м"),
        "mm": _("мм"),
        "pcs": _("шт."),
        "unfit": _("Не помещаются на лист — уточним у мастера:"),
        "moreSheets": _("Ещё листов на схеме: %(n)s"),
        "toOrder": _("Отправить в заявку"),
        "toWhatsapp": _("Отправить в WhatsApp"),
        "askAi": _("Обсудить с консультантом"),
        "openCalc": _("Открыть в калькуляторе"),
        "needParts": _("Добавьте хотя бы одну деталь с длиной и шириной."),
        "badSize": _("Размеры деталей — от 20 до 6000 мм, количество — от 1 до 1000."),
        "pasteNone": _("Не удалось распознать размеры. Пишите так: 720 x 560 - 4"),
        "calcFailed": _("Не удалось рассчитать. Проверьте размеры или напишите нам в WhatsApp."),
        "noConnection": _("Нет связи с сервером. Проверьте интернет."),
        "thinking": _("Консультант считает…"),
        "waSummaryTitle": _("Здравствуйте! Посчитал раскрой на сайте:"),
        "orderSummaryTitle": _("Расчёт с сайта:"),
        "estimate": _("оценка"),
        "grain": _("текстура"),
        "aiAsk": _("Помогите с заказом по этому расчёту:"),
        "waFallback": _("Написать в WhatsApp"),
    }
    return json_script(messages, "assistant-i18n")


@register.simple_tag
def faq_jsonld(faqs):
    """Разметка FAQPage для поисковиков."""
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f.question, "acceptedAnswer": {"@type": "Answer", "text": f.answer}}
            for f in faqs
        ],
    }
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\u003c").replace(">", "\u003e")
    return format_html('<script type="application/ld+json">{}</script>', mark_safe(payload))
