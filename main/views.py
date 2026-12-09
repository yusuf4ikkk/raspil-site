from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET

from orders.forms import OrderForm
from orders.views import order_form_context
from portfolio.models import GalleryImage
from services.models import Service

from .models import FAQ, Advantage, EquipmentFeature, PriceItem, ProcessStep


def index(request):
    initial = {}
    service_slug = request.GET.get("service")
    if service_slug:
        initial["service"] = service_slug
    context = {
        "advantages": Advantage.objects.filter(is_active=True),
        "equipment_features": EquipmentFeature.objects.filter(is_active=True),
        "services": Service.objects.filter(is_active=True),
        "steps": ProcessStep.objects.filter(is_active=True),
        "gallery": GalleryImage.objects.filter(is_published=True, show_on_home=True)[:8],
        "gallery_total": GalleryImage.objects.filter(is_published=True).count(),
        "faqs": FAQ.objects.filter(is_active=True)[:3],
        "price_items": PriceItem.objects.filter(is_active=True, price__isnull=False)[:4],
        "is_home": True,
        **order_form_context(OrderForm(initial=initial)),
    }
    return render(request, "main/index.html", context)


def equipment(request):
    return render(request, "main/equipment.html", {
        "equipment_features": EquipmentFeature.objects.filter(is_active=True),
        "advantages": Advantage.objects.filter(is_active=True),
        "gallery": GalleryImage.objects.filter(is_published=True, category="equipment")[:4],
    })


def process(request):
    return render(request, "main/process.html", {
        "steps": ProcessStep.objects.filter(is_active=True),
        **order_form_context(),
    })


def prices(request):
    items = PriceItem.objects.filter(is_active=True)
    return render(request, "main/prices.html", {
        "price_items": items,
        "has_prices": any(i.price for i in items),
        **order_form_context(),
    })


def faq(request):
    return render(request, "main/faq.html", {"faqs": FAQ.objects.filter(is_active=True)})


def privacy(request):
    return render(request, "main/privacy.html")


@require_GET
@cache_control(max_age=86400)
def robots_txt(request):
    sitemap_url = request.build_absolute_uri(reverse("sitemap"))
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /zayavka/",
        "Disallow: /ky/zayavka/",
        "Disallow: /en/zayavka/",
        "Allow: /",
        "",
        f"Sitemap: {sitemap_url}",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


def error_404(request, exception):
    return render(request, "404.html", status=404)
