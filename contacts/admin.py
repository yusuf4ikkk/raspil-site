from django.contrib import admin
from django.utils.html import format_html
from modeltranslation.admin import TabbedTranslationAdmin

from main.admin import SingletonAdmin

from .models import ContactInfo


@admin.register(ContactInfo)
class ContactInfoAdmin(SingletonAdmin, TabbedTranslationAdmin):
    readonly_fields = ("whatsapp_check", "map_check")
    fieldsets = (
        ("Связь", {"fields": ("phone", "phone_secondary", "email")}),
        ("WhatsApp", {"fields": ("whatsapp", "whatsapp_message", "whatsapp_check")}),
        ("Адрес и график", {"fields": ("address", "address_note", "work_hours")}),
        ("Карта", {"fields": ("map_query", "map_embed_url", "map_check")}),
        ("Соцсети", {"fields": ("telegram", "instagram")}),
    )

    @admin.display(description="Проверить ссылку")
    def whatsapp_check(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">Открыть WhatsApp ↗</a>', obj.whatsapp_url)

    @admin.display(description="Проверить карту")
    def map_check(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">Открыть на карте ↗</a>', obj.map_link)
