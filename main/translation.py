"""Поля, которые можно переводить в админке (django-modeltranslation)."""
from modeltranslation.translator import TranslationOptions, register

from .models import FAQ, Advantage, EquipmentFeature, PriceItem, ProcessStep, SiteSettings


@register(SiteSettings)
class SiteSettingsTR(TranslationOptions):
    fields = (
        "site_name", "site_tagline", "footer_note",
        "hero_eyebrow", "hero_title", "hero_subtitle", "hero_image_alt",
        "advantages_title",
        "equipment_title", "equipment_text", "equipment_image_alt",
        "services_title", "services_lead", "process_title", "gallery_title", "gallery_lead",
        "order_title", "order_lead", "order_success_text",
        "faq_title", "contacts_title", "contacts_lead",
        "seo_title", "seo_description", "seo_keywords",
        "privacy_policy",
    )


@register(Advantage)
class AdvantageTR(TranslationOptions):
    fields = ("title", "text")


@register(EquipmentFeature)
class EquipmentFeatureTR(TranslationOptions):
    fields = ("title", "text")


@register(ProcessStep)
class ProcessStepTR(TranslationOptions):
    fields = ("title", "text")


@register(FAQ)
class FAQTR(TranslationOptions):
    fields = ("question", "answer")


@register(PriceItem)
class PriceItemTR(TranslationOptions):
    fields = ("title", "unit", "note")
