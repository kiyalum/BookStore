from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from orders.models import Order, OrderItem
from store.models import Book

User = get_user_model()


@pytest.mark.django_db
class TestOrderModel:
    def test_order_creation_defaults_and_str(self):
        # Generated with AI, reviewed and modified
        user = User.objects.create_user(
            username="ivan_buyer",
            email="ivan@example.com",
            password="strongpassword123",
        )
        order = Order.objects.create(
            customer=user,
            first_name="Ivan",
            last_name="Petrenko",
            email="ivan@example.com",
            address="Khreshchatyk 1",
            city="Kyiv",
        )
        assert order.status == "created"
        assert order.paid is False
        assert order.stripe_id is None
        assert order.customer == user
        assert str(order) == f"Order #{order.id}"

    def test_order_get_total_cost(self):
        # Generated with AI, reviewed and modified
        book1 = Book.objects.create(title="Book One", author="Author A", price=Decimal("200.00"), stock=10)
        book2 = Book.objects.create(title="Book Two", author="Author B", price=Decimal("150.50"), stock=10)
        order = Order.objects.create(
            first_name="Olena",
            last_name="Koval",
            email="olena@example.com",
            address="Shevchenka 10",
            city="Lviv",
        )
        OrderItem.objects.create(order=order, book=book1, price=Decimal("200.00"), quantity=2)
        OrderItem.objects.create(order=order, book=book2, price=Decimal("150.50"), quantity=1)

        assert order.get_total_cost() == Decimal("550.50")
