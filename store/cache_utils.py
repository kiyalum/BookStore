from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key
from django.conf import settings

BOOK_DETAIL_KEY_PREFIX = 'book_detail'
BOOK_LIST_VERSION_KEY = 'book_list_version'


def get_book_detail_cache_key(book_id: int) -> str:
    return f'{BOOK_DETAIL_KEY_PREFIX}:{book_id}'


def get_book_list_version() -> int:
    version = cache.get(BOOK_LIST_VERSION_KEY)
    if version is None:
        version = 1
        cache.set(BOOK_LIST_VERSION_KEY, version, None)
    return version


def invalidate_book_cache(book_id: int | None = None) -> None:
    """Disables the low-level book cache, list view cache version, and template fragments."""
    if book_id is not None:
        cache.delete(get_book_detail_cache_key(book_id))

    try:
        cache.incr(BOOK_LIST_VERSION_KEY)
    except ValueError:
        cache.set(BOOK_LIST_VERSION_KEY, 2, None)

    for lang_code, _ in settings.LANGUAGES:
        cache.delete(make_template_fragment_key('categories_filter', [lang_code]))
        if book_id is not None:
            cache.delete(make_template_fragment_key('book_card', [book_id, lang_code]))
