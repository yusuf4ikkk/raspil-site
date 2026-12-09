from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _

from contacts.models import ContactInfo

from .models import Service


def service_list(request):
    return render(request, "services/list.html", {"services": Service.objects.filter(is_active=True)})


def service_detail(request, slug):
    service = get_object_or_404(Service, slug=slug, is_active=True)
    others = Service.objects.filter(is_active=True).exclude(pk=service.pk)[:3]
    paragraphs = [p.strip() for p in service.description.split("\n\n") if p.strip()]
    return render(request, "services/detail.html", {
        "service": service, "others": others, "paragraphs": paragraphs,
        "whatsapp_service_url": ContactInfo.load().whatsapp_link(_("Здравствуйте! Интересует услуга: %(service)s") % {"service": service.title}),
    })
