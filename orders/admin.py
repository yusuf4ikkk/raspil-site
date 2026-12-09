from django.contrib import admin
from django.utils.html import format_html

from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("number", "created_at", "name", "phone_link", "material", "quantity_display",
                    "has_file", "status")
    list_display_links = ("number", "name")
    list_editable = ("status",)
    list_filter = ("status", "material", "created_at")
    search_fields = ("name", "phone", "comment")
    date_hierarchy = "created_at"
    list_per_page = 50
    readonly_fields = ("name", "phone_link", "material", "service", "quantity_display", "comment",
                       "file_link", "created_at", "updated_at", "ip_address", "user_agent")
    fieldsets = (
        ("Клиент", {"fields": ("name", "phone_link")}),
        ("Заказ", {"fields": ("material", "service", "quantity_display", "comment", "file_link")}),
        ("Обработка", {"fields": ("status", "manager_note")}),
        ("Служебное", {"fields": ("created_at", "updated_at", "ip_address", "user_agent"),
                       "classes": ("collapse",)}),
    )
    actions = ("mark_in_progress", "mark_done")

    def has_add_permission(self, request):
        return False  # заявки приходят только с сайта

    @admin.display(description="№", ordering="pk")
    def number(self, obj):
        return f"№{obj.pk}"

    @admin.display(description="Телефон")
    def phone_link(self, obj):
        digits = "".join(ch for ch in obj.phone if ch.isdigit())
        return format_html(
            '<a href="tel:+{0}">{1}</a> · <a href="https://wa.me/{0}" target="_blank" rel="noopener">WhatsApp</a>',
            digits, obj.phone,
        )

    @admin.display(description="Количество")
    def quantity_display(self, obj):
        return obj.quantity_display

    @admin.display(description="Файл", boolean=True)
    def has_file(self, obj):
        return bool(obj.attachment)

    @admin.display(description="Чертёж / файл")
    def file_link(self, obj):
        if not obj.attachment:
            return "—"
        return format_html('<a href="{}">⬇ Скачать «{}»</a>', obj.get_file_url(),
                           obj.attachment_name or "файл")

    @admin.action(description="Отметить: в работе (расчёт)")
    def mark_in_progress(self, request, queryset):
        queryset.update(status=Order.Status.IN_PROGRESS)

    @admin.action(description="Отметить: выполнена")
    def mark_done(self, request, queryset):
        queryset.update(status=Order.Status.DONE)
