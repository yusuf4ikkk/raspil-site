from modeltranslation.translator import TranslationOptions, register

from .models import ContactInfo


@register(ContactInfo)
class ContactInfoTR(TranslationOptions):
    fields = ("address", "address_note", "work_hours", "whatsapp_message")
