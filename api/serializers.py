from decimal import Decimal
from django.db import transaction
from rest_framework import serializers
from orders.models import Order, OrderItem
from store.models import Book, Category, UserCart


def _parse_cart_entries(raw_cart_data):
    """Повертає список кортежів (book_id, quantity) з сирого JSON кошика."""
    if not isinstance(raw_cart_data, dict):
        return []

    parsed = []
    for raw_id, entry in raw_cart_data.items():
        try:
            bid = int(raw_id)
            qty = int(entry.get('quantity', 0)) if isinstance(entry, dict) else int(entry)
        except (TypeError, ValueError):
            continue
        if qty > 0:
            parsed.append((bid, qty))
    return parsed


class CategorySerializer(serializers.ModelSerializer):
    books_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'books_count']
        read_only_fields = ['slug']


class BookSerializer(serializers.ModelSerializer):
    category_detail = CategorySerializer(source='category', read_only=True)
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Book
        fields = [
            'id',
            'title',
            'author',
            'price',
            'description',
            'stock',
            'is_active',
            'category',
            'category_detail',
        ]
        read_only_fields = ['is_active']

    @staticmethod
    def validate_price(value):
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("Price must be greater than 0.")
        return value


class CartItemInputSerializer(serializers.Serializer):
    book_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)
    override = serializers.BooleanField(default=False, required=False)


class CartBookSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ['id', 'title', 'author', 'price', 'stock']


class UserCartSerializer(serializers.ModelSerializer):
    items = serializers.SerializerMethodField()
    total_items = serializers.SerializerMethodField()
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = UserCart
        fields = ['id', 'user', 'cart_data', 'items', 'total_items', 'total_price']
        read_only_fields = ['id', 'user', 'cart_data']

    @staticmethod
    def _normalized_entries(obj):
        parsed = _parse_cart_entries(obj.cart_data)
        book_ids = [bid for bid, _ in parsed]
        books_map = {
            b.id: b
            for b in Book.objects.filter(id__in=book_ids, is_active=True)
        }

        result = []
        for bid, qty in parsed:
            book = books_map.get(bid)
            if book:
                effective_qty = min(qty, book.stock) if book.stock > 0 else 0
                subtotal = book.price * Decimal(effective_qty)
                result.append({
                    'book': CartBookSummarySerializer(book).data,
                    'quantity': effective_qty,
                    'subtotal': f"{subtotal:.2f}",
                })
        return result

    def get_items(self, obj):
        return self._normalized_entries(obj)

    def get_total_items(self, obj):
        return sum(item['quantity'] for item in self._normalized_entries(obj))

    def get_total_price(self, obj):
        total = sum(Decimal(item['subtotal']) for item in self._normalized_entries(obj))
        return f"{total:.2f}"


class OrderItemSerializer(serializers.ModelSerializer):
    book_detail = CartBookSummarySerializer(source='book', read_only=True)
    cost = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ['id', 'book', 'book_detail', 'price', 'quantity', 'cost']
        read_only_fields = ['id', 'price', 'cost']

    @staticmethod
    def get_cost(obj):
        return f"{obj.get_cost():.2f}"


class OrderItemCreateSerializer(serializers.Serializer):
    book_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    total_cost = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            'id',
            'customer',
            'first_name',
            'last_name',
            'email',
            'address',
            'city',
            'status',
            'paid',
            'stripe_id',
            'created_at',
            'updated_at',
            'items',
            'total_cost',
        ]
        read_only_fields = ['id', 'customer', 'paid', 'stripe_id', 'created_at', 'updated_at']

    @staticmethod
    def get_total_cost(obj):
        return f"{obj.get_total_cost():.2f}"


class OrderCreateSerializer(serializers.ModelSerializer):
    items = OrderItemCreateSerializer(many=True, required=False, write_only=True)
    from_cart = serializers.BooleanField(default=True, required=False, write_only=True)

    class Meta:
        model = Order
        fields = [
            'id',
            'first_name',
            'last_name',
            'email',
            'address',
            'city',
            'from_cart',
            'items',
            'status',
            'paid',
            'created_at',
        ]
        read_only_fields = ['id', 'status', 'paid', 'created_at']

    @staticmethod
    def _resolve_from_cart(user):
        user_cart = UserCart.objects.filter(user=user).first()
        cart_data = user_cart.cart_data if user_cart else {}
        if not isinstance(cart_data, dict) or not cart_data:
            raise serializers.ValidationError({'cart': 'Cart is empty.'})

        parsed_pairs = _parse_cart_entries(cart_data)
        if not parsed_pairs:
            raise serializers.ValidationError({'cart': 'Cart has no valid items.'})

        book_ids = [bid for bid, _ in parsed_pairs]
        books_map = {
            b.id: b for b in Book.objects.filter(id__in=book_ids, is_active=True)
        }

        resolved = []
        for bid, qty in parsed_pairs:
            book = books_map.get(bid)
            if not book:
                raise serializers.ValidationError({'cart': f"Book id={bid} is unavailable."})
            if book.stock < qty:
                raise serializers.ValidationError(
                    {'cart': f"Insufficient stock for '{book.title}' (available: {book.stock})."}
                )
            resolved.append((book, qty))
        return resolved

    @staticmethod
    def _resolve_explicit_items(explicit_items):
        book_ids = [item['book_id'] for item in explicit_items]
        books_map = {
            b.id: b for b in Book.objects.filter(id__in=book_ids, is_active=True)
        }

        resolved = []
        for item in explicit_items:
            book = books_map.get(item['book_id'])
            if not book:
                raise serializers.ValidationError(
                    {'items': f"Book with id={item['book_id']} not found or inactive."}
                )
            qty = item['quantity']
            if book.stock < qty:
                raise serializers.ValidationError(
                    {'items': f"Insufficient stock for '{book.title}' (available: {book.stock})."}
                )
            resolved.append((book, qty))
        return resolved

    def validate(self, attrs):
        request = self.context['request']
        from_cart = attrs.get('from_cart', True)
        explicit_items = attrs.get('items')

        if explicit_items:
            resolved_items = self._resolve_explicit_items(explicit_items)
        elif from_cart:
            resolved_items = self._resolve_from_cart(request.user)
        else:
            raise serializers.ValidationError({'items': 'Provide items or set from_cart=True.'})

        attrs['_resolved_items'] = resolved_items
        return attrs

    def create(self, validated_data):
        resolved_items = validated_data.pop('_resolved_items')
        from_cart = validated_data.pop('from_cart', True)
        validated_data.pop('items', None)
        user = self.context['request'].user

        with transaction.atomic():
            order = Order.objects.create(
                customer=user,
                status='created',
                paid=False,
                **validated_data,
            )
            OrderItem.objects.bulk_create([
                OrderItem(
                    order=order,
                    book=book,
                    price=book.price,
                    quantity=qty,
                )
                for book, qty in resolved_items
            ])

            if from_cart:
                UserCart.objects.filter(user=user).update(cart_data={})

        return order
