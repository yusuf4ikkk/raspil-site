import logging

from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.core.cache import cache
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_http_methods

from contacts.models import ContactInfo
from main.models import SiteSettings

from .forms import OrderForm
from .models import Order
from .notifications import notify_owner, whatsapp_text_for_client
from .validators import EXTENSIONS_HUMAN

logger = logging.getLogger("orders")


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _wants_json(request):
    return (
        request.headers.get("x-requested-with") == "XMLHttpRequest"
        or "application/json" in request.headers.get("accept", "")
    )


def _rate_limited(ip):
    if not ip:
        return False
    key = f"order-rate:{ip}"
    count = cache.get(key, 0)
    if count >= settings.ORDER_RATE_LIMIT:
        return True
    if count == 0:
        cache.set(key, 1, settings.ORDER_RATE_WINDOW)
    else:
        try:
            cache.incr(key)
        except ValueError:
            cache.set(key, 1, settings.ORDER_RATE_WINDOW)
    return False


def order_form_context(form=None):
    return {
        "order_form": form or OrderForm(),
        "allowed_extensions": EXTENSIONS_HUMAN,
        "max_file_mb": settings.ORDER_FILE_MAX_MB,
    }


@require_http_methods(["GET", "POST"])
def create_order(request):
    """Приём заявки. Работает и через AJAX (JSON-ответ), и обычной отправкой формы."""
    if request.method == "GET":
        initial = {}
        slug = request.GET.get("service")
        if slug:
            initial["service"] = slug
        return render(request, "orders/order_page.html", order_form_context(OrderForm(initial=initial)))

    form = OrderForm(request.POST, request.FILES)
    ip = _client_ip(request)

    if form.is_valid() and _rate_limited(ip):
        message = _("Слишком много заявок подряд. Попробуйте через несколько минут или напишите нам в WhatsApp.")
        if _wants_json(request):
            return JsonResponse({"ok": False, "message": message, "errors": {}}, status=429)
        form.add_error(None, message)

    if form.is_valid():
        order = form.save(commit=False)
        order.ip_address = ip
        order.user_agent = request.headers.get("user-agent", "")[:255]
        order.save()
        logger.info("Новая заявка №%s от %s", order.pk, order.name)
        notify_owner(order)

        request.session["last_order_id"] = order.pk
        if _wants_json(request):
            contacts = ContactInfo.load()
            return JsonResponse({
                "ok": True,
                "order_id": order.pk,
                "message": SiteSettings.load().order_success_text,
                "whatsapp_url": contacts.whatsapp_link(whatsapp_text_for_client(order)),
            })
        return redirect("orders:thanks")

    if _wants_json(request):
        errors = {field: [str(e) for e in errs] for field, errs in form.errors.items()}
        return JsonResponse(
            {"ok": False, "message": _("Проверьте, пожалуйста, поля формы."), "errors": errors}, status=400
        )
    return render(request, "orders/order_page.html", order_form_context(form), status=400)


def thanks(request):
    order = None
    order_id = request.session.get("last_order_id")
    if order_id:
        order = Order.objects.filter(pk=order_id).select_related("material").first()
    if not order:
        return redirect("main:index")
    whatsapp_url = ContactInfo.load().whatsapp_link(whatsapp_text_for_client(order))
    return render(request, "orders/thanks.html", {"order": order, "whatsapp_dup_url": whatsapp_url})


@staff_member_required
def order_file(request, pk):
    """Скачивание чертежа из заявки — только для сотрудников."""
    order = get_object_or_404(Order, pk=pk)
    if not order.attachment or not order.attachment.storage.exists(order.attachment.name):
        raise Http404("Файл не найден")
    return FileResponse(
        order.attachment.open("rb"),
        as_attachment=True,
        filename=order.attachment_name or order.attachment.name.rsplit("/", 1)[-1],
    )
