from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Book, Category
from .cache_utils import invalidate_book_cache


@receiver([post_save, post_delete], sender=Book)
def on_book_change(sender, instance, **kwargs):
    invalidate_book_cache(book_id=instance.id)


@receiver([post_save, post_delete], sender=Category)
def on_category_change(sender, instance, **kwargs):
    invalidate_book_cache(book_id=None)
