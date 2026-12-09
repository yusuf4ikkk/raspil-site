from django.shortcuts import render

from .models import GalleryImage


def gallery(request):
    images = GalleryImage.objects.filter(is_published=True)
    used = set(images.values_list("category", flat=True))
    categories = [(value, label) for value, label in GalleryImage.Category.choices if value in used]
    return render(request, "portfolio/gallery.html", {"images": images, "categories": categories})
