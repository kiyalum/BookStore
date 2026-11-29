from decimal import Decimal
import factory
from store.tests.factories import UserFactory, BookFactory
from orders.models import Order, OrderItem


class OrderFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Order

    customer = factory.SubFactory(UserFactory)
    first_name = "Ivan"
    last_name = "Petrenko"
    email = "ivan@example.com"
    address = "Shevchenka Ave, 10"
    city = "Kyiv"
    status = "created"
    paid = False


class OrderItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = OrderItem

    order = factory.SubFactory(OrderFactory)
    book = factory.SubFactory(BookFactory)
    price = Decimal("250.00")
    quantity = 1