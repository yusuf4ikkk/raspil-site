import logging

from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import translation
from django.utils.translation import gettext as _

logger = logging.getLogger("orders")


def order_summary(order):
    lines = [
        f"Заявка №{order.pk}",
        f"Имя: {order.name}",
        f"Телефон: {order.phone}",
        f"Материал: {order.material or 'не указан'}",
        f"Количество: {order.quantity_display}",
    ]
    if order.service:
        lines.append(f"Услуга: {order.service}")
    if order.comment:
        lines.append(f"Комментарий: {order.comment}")
    if order.attachment:
        lines.append(f"Файл: {order.attachment_name or 'приложен'}")
    return "\n".join(lines)


def whatsapp_text_for_client(order):
    """Сообщение, которым клиент может продублировать заявку в WhatsApp."""
    parts = [_("Здравствуйте! Я оставил(а) заявку №%(id)s на сайте.") % {"id": order.pk},
             _("Имя: %(name)s") % {"name": order.name}]
    if order.material:
        parts.append(_("Материал: %(material)s") % {"material": order.material})
    if order.quantity:
        parts.append(_("Количество: %(qty)s") % {"qty": order.quantity_display})
    if order.attachment:
        parts.append(_("Чертёж приложил(а) к заявке на сайте."))
    return "\n".join(parts)


def notify_owner(order):
    """Письмо владельцу о новой заявке. Ошибки почты не мешают сохранению заявки."""
    recipients = getattr(settings, "ORDER_NOTIFY_EMAILS", [])
    if not recipients:
        return False
    admin_url = settings.SITE_URL + reverse("admin:orders_order_change", args=[order.pk])
    with translation.override("ru"):  # письмо владельцу всегда на русском
        body = order_summary(order) + f"\n\nОткрыть в админке: {admin_url}\n"
    try:
        send_mail(
            subject=f"Новая заявка №{order.pk} — {order.name}",
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipients,
            fail_silently=False,
        )
        return True
    except Exception:  # noqa: BLE001 — не теряем заявку из-за почты
        logger.exception("Не удалось отправить уведомление о заявке №%s", order.pk)
        return False
