from django.contrib import admin
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html
from modeltranslation.admin import TabbedTranslationAdmin

from .models import FAQ, Advantage, EquipmentFeature, PriceItem, ProcessStep, SiteSettings


class SingletonAdmin(admin.ModelAdmin):
    """Админка для моделей с единственной записью: сразу открывает форму редактирования."""

    def has_add_permission(self, request):
        return not self.model.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj = self.model.load()
        meta = self.model._meta
        return redirect(reverse(f"admin:{meta.app_label}_{meta.model_name}_change", args=[obj.pk]))


def image_preview(field_file, height=90):
    if not field_file:
        return "—"
    return format_html(
        '<img src="{}" style="height:{}px;border-radius:6px;object-fit:cover" alt="">', field_file.url, height
    )


@admin.register(SiteSettings)
class SiteSettingsAdmin(SingletonAdmin, TabbedTranslationAdmin):
    readonly_fields = ("hero_preview", "equipment_preview", "og_preview", "updated_at")
    fieldsets = (
        ("Бренд", {"fields": ("site_name", "site_tagline", "footer_note")}),
        ("Первый экран (Hero)", {
            "fields": ("hero_eyebrow", "hero_title", "hero_subtitle", "hero_image", "hero_preview", "hero_image_alt"),
            "description": "Фотография станка становится фоном первого экрана. Лучше горизонтальное фото от 1920 px. "
                           "Тексты переводятся на вкладках RU / KY / EN; пустой перевод заменяется русским текстом.",
        }),
        ("Преимущества", {"fields": ("advantages_title",)}),
        ("Оборудование", {
            "fields": ("equipment_title", "equipment_text", "equipment_image", "equipment_preview",
                       "equipment_image_alt"),
        }),
        ("Услуги, процесс, галерея", {
            "fields": ("services_title", "services_lead", "process_title", "gallery_title", "gallery_lead"),
        }),
        ("Форма заявки", {"fields": ("order_title", "order_lead", "order_success_text")}),
        ("FAQ и контакты", {"fields": ("faq_title", "contacts_title", "contacts_lead")}),
        ("SEO и соцсети", {
            "fields": ("seo_title", "seo_description", "seo_keywords", "og_image", "og_preview"),
            "classes": ("collapse",),
        }),
        ("Политика конфиденциальности", {"fields": ("privacy_policy",), "classes": ("collapse",)}),
        ("Служебное", {"fields": ("updated_at",)}),
    )

    @admin.display(description="Текущее фото")
    def hero_preview(self, obj):
        return image_preview(obj.hero_image, 140)

    @admin.display(description="Текущее фото")
    def equipment_preview(self, obj):
        return image_preview(obj.equipment_image, 140)

    @admin.display(description="Текущее изображение")
    def og_preview(self, obj):
        return image_preview(obj.og_image, 100)


class OrderedAdmin(TabbedTranslationAdmin):
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)


@admin.register(Advantage)
class AdvantageAdmin(OrderedAdmin):
    list_display = ("title", "text", "icon", "order", "is_active")


@admin.register(EquipmentFeature)
class EquipmentFeatureAdmin(OrderedAdmin):
    list_display = ("title", "text", "order", "is_active")


@admin.register(ProcessStep)
class ProcessStepAdmin(OrderedAdmin):
    list_display = ("title", "text", "order", "is_active")


@admin.register(FAQ)
class FAQAdmin(OrderedAdmin):
    list_display = ("question", "order", "is_active")
    search_fields = ("question", "answer")


@admin.register(PriceItem)
class PriceItemAdmin(OrderedAdmin):
    list_display = ("title", "price", "price_from", "unit", "order", "is_active")
    list_editable = ("price", "price_from", "order", "is_active")
