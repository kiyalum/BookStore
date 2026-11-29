# AI Code Review — Книжковий магазин

У межах завдання проведено AI code review трьох складних views проєкту:
1. `order_create` (`orders/views.py`)
2. `CustomLoginView` (`store/views.py`)
3. `payment_process` (`orders/views.py`)

---

## 1. `order_create` (`orders/views.py`)

### Оригінальний код
```python
import stripe
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.contrib import messages
from cart.cart import Cart
from orders.forms import OrderCreateForm
from orders.models import Order, OrderItem

def order_create(request):
    cart = Cart(request)

    if not cart:
        messages.error(request, "Your cart is empty.")
        return redirect('cart:cart_detail')

    for item in cart:
        book = item['book']
        cart_quantity = item['quantity']

        if cart_quantity > book.stock:
            if book.stock == 0:
                messages.error(request, f"Unfortunately, the book '{book.title}' is sold out and no longer available.")
            else:
                messages.error(
                    request,
                    f"Unfortunately, the book '{book.title}' is only available in stock in quantity {book.stock} pieces."
                )
            cart.add(book=book, quantity=book.stock, override_quantity=True, check_stock=False)
            return redirect('cart:cart_detail')

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    order = form.save(commit=False)
                    if request.user.is_authenticated:
                        order.customer = request.user
                    order.save()
                    line_items = []
                    for item in cart:
                        book = item['book']
                        quantity = item['quantity']
                        OrderItem.objects.create(
                            order=order,
                            book=book,
                            price=item['price'],
                            quantity=quantity
                        )
                        line_items.append({
                            'price_data': {
                                'currency': 'UAH',
                                'product_data': {
                                    'name': book.title,
                                },
                                'unit_amount': int(item['price'] * 100),
                            },
                            'quantity': quantity,
                        })
                    request.session['order_id'] = order.id
                    checkout_session = stripe.checkout.Session.create(
                        line_items=line_items,
                        mode='payment',
                        success_url=request.build_absolute_uri(reverse('orders:payment_completed', args=[order.id])),
                        cancel_url=request.build_absolute_uri(reverse('orders:payment_canceled', args=[order.id])),
                    )
                return redirect(checkout_session.url, code=303)
            except Exception as ex:
                messages.error(request, f"An error occurred while creating the order: {ex}")
                return redirect('cart:cart_detail')
    else:
        initial_data = {}
        if request.user.is_authenticated:
            initial_data = {
                'first_name': getattr(request.user, 'first_name', ''),
                'last_name': getattr(request.user, 'last_name', ''),
                'email': getattr(request.user, 'email', ''),
                'phone': getattr(request.user, 'phone', ''),
                'address': getattr(request.user, 'address', ''),
                'city': getattr(request.user, 'city', ''),
            }
        form = OrderCreateForm(initial=initial_data)

    return render(request, 'orders/order_create.html', {'cart': cart, 'form': form})
```

---

### AI рекомендації

1) Використовувати Decimal та .quantize(Decimal('1')) для розрахунку unit_amount у копійках замість множення на 100 і приведення до int.
2) Застосувати bulk_create для створення OrderItem та зберегти checkout_session.id у order.stripe_id.
3) Прибрати зайве поле 'phone' із initial_data, оскільки воно відсутнє у OrderCreateForm та моделі Order.
4) Задавати статус 303 через response.status_code = 303 після redirect(checkout_session.url).

---

### Фінальний код
```Python
from decimal import Decimal
import stripe
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.contrib import messages
from cart.cart import Cart
from orders.forms import OrderCreateForm
from orders.models import Order, OrderItem


def _build_stripe_line_items(items):
    """Forms a list of line_items for Stripe Checkout in kopecks (UAH)."""
    line_items = []
    for item in items:
        unit_amount = int((item['price'] * Decimal('100')).quantize(Decimal('1')))
        line_items.append({
            'price_data': {
                'currency': 'UAH',
                'product_data': {
                    'name': item['book'].title,
                },
                'unit_amount': unit_amount,
            },
            'quantity': item['quantity'],
        })
    return line_items


def order_create(request):
    """Checks cart and stock levels, creates order, and launches Stripe Checkout."""
    cart = Cart(request)

    if not cart:
        messages.error(request, "Your cart is empty.")
        return redirect('cart:cart_detail')

    for item in cart:
        book = item['book']
        cart_quantity = item['quantity']

        if cart_quantity > book.stock:
            if book.stock == 0:
                messages.error(
                    request,
                    f"Unfortunately, the book '{book.title}' is sold out and no longer available."
                )
            else:
                messages.error(
                    request,
                    f"Unfortunately, the book '{book.title}' is only available in stock in quantity {book.stock} pieces."
                )
            cart.add(book=book, quantity=book.stock, override_quantity=True, check_stock=False)
            return redirect('cart:cart_detail')

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            try:
                items_snapshot = list(cart)
                with transaction.atomic():
                    order = form.save(commit=False)
                    if request.user.is_authenticated:
                        order.customer = request.user
                    order.save()

                    OrderItem.objects.bulk_create(
                        OrderItem(
                            order=order,
                            book=item['book'],
                            price=item['price'],
                            quantity=item['quantity'],
                        )
                        for item in items_snapshot
                    )

                line_items = _build_stripe_line_items(items_snapshot)
                checkout_session = stripe.checkout.Session.create(
                    line_items=line_items,
                    mode='payment',
                    client_reference_id=order.id,
                    success_url=request.build_absolute_uri(
                        reverse('orders:payment_completed', args=[order.id])
                    ),
                    cancel_url=request.build_absolute_uri(
                        reverse('orders:payment_canceled', args=[order.id])
                    ),
                )
                order.stripe_id = checkout_session.id
                order.save(update_fields=['stripe_id'])
                request.session['order_id'] = order.id

                response = redirect(checkout_session.url)
                response.status_code = 303
                return response
            except Exception as ex:
                messages.error(request, f"An error occurred while creating the order: {ex}")
                return redirect('cart:cart_detail')
    else:
        initial_data = {}
        if request.user.is_authenticated:
            initial_data = {
                'first_name': getattr(request.user, 'first_name', ''),
                'last_name': getattr(request.user, 'last_name', ''),
                'email': getattr(request.user, 'email', ''),
                'address': getattr(request.user, 'address', ''),
                'city': getattr(request.user, 'city', ''),
            }
        form = OrderCreateForm(initial=initial_data)

    return render(request, 'orders/order_create.html', {'cart': cart, 'form': form})
```

---

## 2. CustomLoginView (store/views.py)

### Оригінальний код
```python
from django.contrib.auth.views import LoginView
from store.models import UserCart, Book


class CustomLoginView(LoginView):
    template_name = 'store/login.html'
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.request.user
        session_cart = self.request.session.get('cart', {})
        if session_cart:
            user_cart, created = UserCart.objects.get_or_create(user=user)
            for book_id, item_data in session_cart.items():
                try:
                    book = Book.objects.get(id=int(book_id))
                except Book.DoesNotExist:
                    continue

                guest_quantity = item_data['quantity']

                if book_id in user_cart.cart_data:
                    current_quantity = user_cart.cart_data[book_id]['quantity']
                    new_quantity = current_quantity + guest_quantity
                    user_cart.cart_data[book_id]['quantity'] = min(new_quantity, book.stock)
                else:
                    item_data['quantity'] = min(guest_quantity, book.stock)
                    user_cart.cart_data[book_id] = item_data
            user_cart.save()
            if 'cart' in self.request.session:
                del self.request.session['cart']
        return response
```

---

### AI рекомендації

1) Завантажувати книги одним запитом (Book.objects.filter(id__in=...)) замість окремого Book.objects.get() на кожну позицію кошика (усунення N+1 запитів).
2) Додати захист від некоректних ключів/значень у сесії та перевірку залишків на складі (book.stock > 0).
3) Обгорнути оновлення UserCart у transaction.atomic().

---

### Фінальний код
```Python
from django.db import transaction
from django.contrib.auth.views import LoginView
from store.models import UserCart, Book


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
```

---

## 3. payment_process (orders/views.py)

### Оригінальний код
```python
import stripe
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from orders.models import Order


def payment_process(request, order_id):
    """Create session for paid in Stripe Checkout"""
    order = get_object_or_404(Order, id=order_id)
    if request.method == 'POST':
        success_url = request.build_absolute_uri(reverse("orders:payment_completed", args=[order.id]))
        cancel_url = request.build_absolute_uri(reverse("orders:payment_canceled", args=[order.id]))

        session_data = {
            'line_items': [],
            'mode': 'payment',
            'client_reference_id': order.id,
            'success_url': success_url,
            'cancel_url': cancel_url,
        }

        for item in order.items.all():
            session_data['line_items'].append({
                'price_data': {
                    'unit_amount': int(item.price * 100),
                    'currency': "UAH",
                    'product_data': {
                        'name': item.book.title,
                    },
                },
                'quantity': item.quantity,
            })

        try:
            session = stripe.checkout.Session.create(**session_data)
            order.stripe_id = session.id
            order.save()
            return redirect(session.url, code=303)
        except Exception as ex:
            return render(request, 'orders/payment_errors.html', {'error': str(ex)})

    return render(request, 'orders/process.html', {'order': order})
```

---

### AI рекомендації
1) Перевіряти, чи замовлення ще не оплачено (order.paid), щоб уникнути повторного створення платіжної сесії для вже оплаченого замовлення.
2) Використовувати .select_related('book') при обході order.items та Decimal для коректного переведення ціни у копійки.
3) Коректно задавати код відповіді 303 для редиректу.

---

### Фінальний код
```python
from decimal import Decimal
import stripe
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.contrib import messages
from orders.models import Order


def _build_stripe_line_items_from_order(order):
    """Generates a list of line_items for Stripe Checkout based on order items."""
    line_items = []
    for item in order.items.select_related('book'):
        unit_amount = int((item.price * Decimal('100')).quantize(Decimal('1')))
        line_items.append({
            'price_data': {
                'unit_amount': unit_amount,
                'currency': 'UAH',
                'product_data': {
                    'name': item.book.title,
                },
            },
            'quantity': item.quantity,
        })
    return line_items


def payment_process(request, order_id):
    """Creates a Stripe Checkout payment session for the existing order `order_id`."""
    order = get_object_or_404(Order, id=order_id)

    if order.paid:
        messages.info(request, f"Order #{order.id} has already been paid.")
        return redirect('orders:payment_completed', order_id=order.id)

    if request.method == 'POST':
        success_url = request.build_absolute_uri(reverse("orders:payment_completed", args=[order.id]))
        cancel_url = request.build_absolute_uri(reverse("orders:payment_canceled", args=[order.id]))

        session_data = {
            'line_items': _build_stripe_line_items_from_order(order),
            'mode': 'payment',
            'client_reference_id': order.id,
            'success_url': success_url,
            'cancel_url': cancel_url,
        }

        try:
            session = stripe.checkout.Session.create(**session_data)
            order.stripe_id = session.id
            order.save(update_fields=['stripe_id'])
            response = redirect(session.url)
            response.status_code = 303
            return response
        except Exception as ex:
            return render(request, 'orders/payment_errors.html', {'error': str(ex)})

    return render(request, 'orders/process.html', {'order': order})
```
