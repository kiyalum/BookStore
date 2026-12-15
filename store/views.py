from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.core.cache import cache
from django.db import connections, transaction
from django.db.utils import OperationalError
from django.http import Http404, JsonResponse
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from cart.forms import CartAddBookForm

from .forms import BookForm, UserRegistrationForm
from .models import Book, Category, UserCart



class UserRegisterView(CreateView):
    form_class = UserRegistrationForm
    template_name = 'store/register.html'
    success_url = reverse_lazy('store:login')


class CustomLoginView(LoginView):
    """Authenticates the user and merges the guest cart from the session with the cart in the database."""
    template_name = 'store/login.html'
    redirect_authenticated_user = True

    def form_valid(self, form):
        """Logs in and moves items from the guest session cart to the UserCart."""
        response = super().form_valid(form)
        session_cart = self.request.session.get('cart')

        if isinstance(session_cart, dict) and session_cart:
            valid_book_ids = []
            for raw_id in session_cart.keys():
                try:
                    valid_book_ids.append(int(raw_id))
                except (TypeError, ValueError):
                    continue

            books_by_id = {
                book.id: book
                for book in Book.objects.filter(id__in=valid_book_ids)
            }

            with transaction.atomic():
                user_cart, _ = UserCart.objects.get_or_create(user=self.request.user)
                cart_data = user_cart.cart_data if isinstance(user_cart.cart_data, dict) else {}

                for book_id, item_data in session_cart.items():
                    try:
                        parsed_id = int(book_id)
                        guest_quantity = int(item_data.get('quantity', 0))
                    except (TypeError, ValueError, AttributeError):
                        continue

                    book = books_by_id.get(parsed_id)
                    if not book or guest_quantity <= 0:
                        continue

                    safe_stock = max(0, int(book.stock))
                    if safe_stock <= 0:
                        continue

                    str_id = str(parsed_id)
                    existing_item = cart_data.get(str_id)
                    if isinstance(existing_item, dict):
                        current_quantity = int(existing_item.get('quantity', 0))
                        merged_quantity = min(current_quantity + guest_quantity, safe_stock)
                        existing_item['quantity'] = merged_quantity
                        cart_data[str_id] = existing_item
                    else:
                        new_item = dict(item_data)
                        new_item['quantity'] = min(guest_quantity, safe_stock)
                        cart_data[str_id] = new_item

                user_cart.cart_data = cart_data
                user_cart.save(update_fields=['cart_data'])

            if 'cart' in self.request.session:
                del self.request.session['cart']

        return response


class CustomLogoutView(LogoutView):
    next_page = reverse_lazy('store:book_list')

    def dispatch(self, request, *args, **kwargs):
        cart_data = request.session.get('cart')
        response = super().dispatch(request, *args, **kwargs)
        if cart_data:
            request.session['cart'] = cart_data
            request.session.modified = True
        return response


class BookListView(ListView):
    model = Book
    template_name = "store/book_list.html"
    context_object_name = "books"
    paginate_by = 4

    def get_queryset(self):
        queryset = super().get_queryset().filter(is_active=True).select_related("category")
        query = self.request.GET.get("q")
        if query:
            queryset = queryset.filter(title__icontains=query)

        category_id = self.request.GET.get("category")
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.all()
        return context


class BookDetailView(DetailView):
    model = Book
    template_name = "store/book_detail.html"
    context_object_name = "book"

    def get_object(self, queryset=None):
        book_id = self.kwargs.get(self.pk_url_kwarg)
        book = (
            Book.objects.select_related('category')
            .filter(pk=book_id, is_active=True)
            .first()
        )
        if book is None:
            raise Http404("Book not found")
        return book

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cart_product_form'] = CartAddBookForm(initial={'quantity': 1, 'override': False})
        return context


class BookCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Book
    form_class = BookForm
    template_name = "store/book_form.html"
    success_url = reverse_lazy("store:book_list")
    permission_required = 'store.add_book'


class BookUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Book
    form_class = BookForm
    template_name = "store/book_form.html"
    success_url = reverse_lazy("store:book_list")
    permission_required = 'store.change_book'

    def get_initial(self):
        initial = super().get_initial()
        if self.object.category:
            initial["category_name"] = self.object.category.name
        return initial


class BookDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Book
    template_name = "store/book_confirm_delete.html"
    success_url = reverse_lazy("store:book_list")
    permission_required = 'store.delete_book'

    def form_valid(self, form):
        self.object = self.get_object()
        self.object.is_active = False
        self.object.save()

        category = self.object.category
        if category:
            active_books_count = category.books.filter(is_active=True).count()
            if active_books_count == 0:
                category.delete()

        return redirect(self.success_url)


@never_cache
@require_GET
def health_check(request):
    status = {"status": "ok", "database": "ok", "cache": "ok"}
    http_status = 200

    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1;")
            cursor.fetchone()
    except OperationalError as exc:
        status["database"] = f"error: {exc}"
        status["status"] = "degraded"
        http_status = 503

    try:
        cache.set("healthcheck_probe", "1", timeout=5)
        if cache.get("healthcheck_probe") != "1":
            status["cache"] = "error: read/write mismatch"
            if status["status"] == "ok":
                status["status"] = "degraded"
    except Exception as exc:
        status["cache"] = f"error: {exc}"
        if status["status"] == "ok":
            status["status"] = "degraded"

    return JsonResponse(status, status=http_status)

