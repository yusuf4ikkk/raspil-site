from modeltranslation.translator import TranslationOptions, register

from .models import GalleryImage


@register(GalleryImage)
class GalleryImageTR(TranslationOptions):
    fields = ("title", "alt")
