from django.contrib import admin
from modeltranslation.admin import TabbedTranslationAdmin

from main.admin import image_preview

from .models import GalleryImage


@admin.register(GalleryImage)
class GalleryImageAdmin(TabbedTranslationAdmin):
    list_display = ("thumb", "title", "category", "is_placeholder", "show_on_home", "is_published", "order")
    list_display_links = ("thumb", "title")
    list_editable = ("show_on_home", "is_published", "order")
    list_filter = ("category", "is_published", "show_on_home", "is_placeholder")
    search_fields = ("title", "alt")
    readonly_fields = ("preview", "created_at")
    fields = ("title", "category", "image", "preview", "alt", "is_placeholder", "show_on_home",
              "is_published", "order", "created_at")

    @admin.display(description="Фото")
    def thumb(self, obj):
        return image_preview(obj.image, 56)

    @admin.display(description="Текущее фото")
    def preview(self, obj):
        return image_preview(obj.image, 180)
