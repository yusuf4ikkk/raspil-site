from django.contrib import admin
from modeltranslation.admin import TabbedTranslationAdmin

from main.admin import image_preview

from .models import Material, Service


@admin.register(Service)
class ServiceAdmin(TabbedTranslationAdmin):
    list_display = ("thumb", "title", "slug", "order", "is_active")
    list_display_links = ("thumb", "title")
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "short_description", "description")
    prepopulated_fields = {"slug": ("title_ru",)}
    readonly_fields = ("preview",)
    fields = ("title", "slug", "short_description", "description", "image", "preview", "image_alt",
              "seo_description", "order", "is_active")

    @admin.display(description="Фото")
    def thumb(self, obj):
        return image_preview(obj.image, 48)

    @admin.display(description="Текущее фото")
    def preview(self, obj):
        return image_preview(obj.image, 140)


@admin.register(Material)
class MaterialAdmin(TabbedTranslationAdmin):
    list_display = ("name", "order", "is_active")
    list_editable = ("order", "is_active")
