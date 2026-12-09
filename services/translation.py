from modeltranslation.translator import TranslationOptions, register

from .models import Material, Service


@register(Service)
class ServiceTR(TranslationOptions):
    fields = ("title", "short_description", "description", "image_alt", "seo_description")


@register(Material)
class MaterialTR(TranslationOptions):
    fields = ("name",)
