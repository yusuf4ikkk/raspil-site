from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Order


@receiver(post_delete, sender=Order)
def delete_order_file(sender, instance, **kwargs):
    """Удаляем приложенный файл вместе с заявкой (в том числе при массовом удалении в админке)."""
    if instance.attachment:
        storage, name = instance.attachment.storage, instance.attachment.name
        if storage.exists(name):
            storage.delete(name)
