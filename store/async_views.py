from django.http import JsonResponse
from django.shortcuts import aget_object_or_404
from django.views.decorators.http import require_GET
from .models import Book, Category


@require_GET
async def async_catalog_stats(request):
    """Asynchronous directory statistics via account()."""
    total_active_books = await Book.objects.filter(is_active=True).acount()
    in_stock_books = await Book.objects.filter(is_active=True, stock__gt=0).acount()
    total_categories = await Category.objects.acount()

    return JsonResponse({
        "total_active_books": total_active_books,
        "in_stock_books": in_stock_books,
        "total_categories": total_categories,
    })


@require_GET
async def async_book_stock(request, book_id: int):
    """Asynchronously retrieve the current book balance via get_object_or_404 / agent()."""
    book = await aget_object_or_404(Book, id=book_id, is_active=True)
    return JsonResponse({
        "id": book.id,
        "title": book.title,
        "stock": book.stock,
        "price": str(book.price),
        "in_stock": book.stock > 0,
    })


@require_GET
async def async_book_search(request):
    """Asynchronous book search with streaming iteration via async for."""
    query = request.GET.get("q", "").strip()
    qs = Book.objects.filter(is_active=True).select_related("category")
    if query:
        qs = qs.filter(title__icontains=query)

    results = []
    async for book in qs[:20]:
        results.append({
            "id": book.id,
            "title": book.title,
            "author": book.author,
            "price": str(book.price),
            "stock": book.stock,
            "category": book.category.name if book.category else None,
        })

    return JsonResponse({"query": query, "count": len(results), "results": results})