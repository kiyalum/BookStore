from django.db import transaction
from django.db.models import Count, Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView
from orders.models import Order
from store.models import Book, Category, UserCart
from .filters import BookFilter, CategoryFilter, OrderFilter
from .permissions import IsOrderOwnerOrAdmin, IsOwnerOrReadOnly
from .serializers import (BookSerializer, CartItemInputSerializer, CategorySerializer,
                          OrderCreateSerializer, OrderSerializer, UserCartSerializer)


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    filterset_class = CategoryFilter
    search_fields = ['name', 'slug']
    ordering_fields = ['id', 'name']

    def get_queryset(self):
        return Category.objects.annotate(
            books_count=Count('books', filter=Q(books__is_active=True))
        )

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [IsAuthenticatedOrReadOnly()]


class BookViewSet(viewsets.ModelViewSet):
    serializer_class = BookSerializer
    filterset_class = BookFilter
    search_fields = ['title', 'author', 'description']
    ordering_fields = ['id', 'title', 'author', 'price', 'stock']

    def get_queryset(self):
        qs = Book.objects.select_related('category')
        if self.action == 'list' and not (self.request.user and self.request.user.is_staff):
            qs = qs.filter(is_active=True)
        return qs

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [IsAuthenticatedOrReadOnly()]

    def perform_destroy(self, instance):
        category = instance.category
        instance.is_active = False
        instance.save(update_fields=['is_active'])

        if category and not category.books.filter(is_active=True).exists():
            category.delete()


class CartViewSet(viewsets.GenericViewSet):
    serializer_class = UserCartSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]

    def _get_or_create_cart(self, user):
        cart, _ = UserCart.objects.get_or_create(user=user, defaults={'cart_data': {}})
        if not isinstance(cart.cart_data, dict):
            cart.cart_data = {}
            cart.save(update_fields=['cart_data'])
        self.check_object_permissions(self.request, cart)
        return cart

    def list(self, request):
        cart = self._get_or_create_cart(request.user)
        serializer = self.get_serializer(cart)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='items')
    def add_item(self, request):
        serializer = CartItemInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        book_id = serializer.validated_data['book_id']
        quantity = serializer.validated_data['quantity']
        override = serializer.validated_data.get('override', False)

        try:
            book = Book.objects.get(pk=book_id, is_active=True)
        except Book.DoesNotExist:
            return Response(
                {'detail': 'Book not found or inactive.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if book.stock <= 0:
            return Response(
                {'detail': f"Book '{book.title}' is out of stock."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cart = self._get_or_create_cart(request.user)
        cart_data = dict(cart.cart_data)
        str_id = str(book.id)
        current_qty = 0
        if str_id in cart_data and isinstance(cart_data[str_id], dict):
            current_qty = int(cart_data[str_id].get('quantity', 0))

        target_qty = quantity if override else (current_qty + quantity)
        if target_qty > book.stock:
            return Response(
                {'detail': f"Requested quantity ({target_qty}) exceeds available stock ({book.stock})."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cart_data[str_id] = {
            'quantity': target_qty,
            'price': str(book.price),
        }
        cart.cart_data = cart_data
        cart.save(update_fields=['cart_data'])

        return Response(self.get_serializer(cart).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['delete'], url_path=r'items/(?P<book_id>\d+)')
    def remove_item(self, request, book_id=None):
        cart = self._get_or_create_cart(request.user)
        cart_data = dict(cart.cart_data)
        str_id = str(book_id)
        if str_id not in cart_data:
            return Response({'detail': 'Item not in cart.'}, status=status.HTTP_404_NOT_FOUND)

        del cart_data[str_id]
        cart.cart_data = cart_data
        cart.save(update_fields=['cart_data'])
        return Response(self.get_serializer(cart).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='clear')
    def clear(self, request):
        cart = self._get_or_create_cart(request.user)
        cart.cart_data = {}
        cart.save(update_fields=['cart_data'])
        return Response(self.get_serializer(cart).data, status=status.HTTP_200_OK)


class OrderViewSet(viewsets.ModelViewSet):
    filterset_class = OrderFilter
    search_fields = ['email', 'first_name', 'last_name', 'city']
    ordering_fields = ['id', 'created_at', 'updated_at', 'status']

    def get_queryset(self):
        qs = Order.objects.prefetch_related('items__book')
        if self.request.user.is_staff:
            return qs
        return qs.filter(customer=self.request.user)

    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        return OrderSerializer

    def get_permissions(self):
        if self.action in ['retrieve', 'update', 'partial_update', 'destroy', 'mark_paid', 'cancel']:
            return [IsAuthenticated(), IsOrderOwnerOrAdmin()]
        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        output = OrderSerializer(order, context=self.get_serializer_context())
        return Response(output.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='mark-paid')
    def mark_paid(self, request, pk=None):
        _ = pk
        order = self.get_object()
        if order.status == 'canceled':
            return Response(
                {'detail': 'Canceled order cannot be marked as paid.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not order.paid:
            with transaction.atomic():
                order.paid = True
                order.status = 'paid'
                order.save(update_fields=['paid', 'status', 'updated_at'])
                for item in order.items.select_related('book'):
                    book = item.book
                    book.stock = max(0, book.stock - item.quantity)
                    book.save(update_fields=['stock'])
        return Response(OrderSerializer(order, context=self.get_serializer_context()).data)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        _ = pk
        order = self.get_object()
        if order.paid:
            return Response(
                {'detail': 'Paid order cannot be canceled via this endpoint.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        order.status = 'canceled'
        order.save(update_fields=['status', 'updated_at'])
        return Response(OrderSerializer(order, context=self.get_serializer_context()).data)


class HealthCheckAPIView(APIView):
    permission_classes = []

    @staticmethod
    def get(request):
        return Response({'status': 'ok', 'path': request.path})
