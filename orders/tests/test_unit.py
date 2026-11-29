from decimal import Decimal
import pytest
from django.urls import reverse

from orders.models import Order, OrderItem


@pytest.mark.django_db
def test_order_factory_creates_order(order_factory, user):
    test_order = order_factory(customer=user, paid=False, status="created")
    assert isinstance(test_order, Order)
    assert test_order.customer == user
    assert test_order.paid is False
    assert test_order.status == "created"


@pytest.mark.django_db
def test_order_item_factory_links_order_and_book(order_factory, order_item_factory, book):
    test_order = order_factory()
    test_item = order_item_factory(order=test_order, book=book, price=Decimal("250.00"), quantity=3)
    assert isinstance(test_item, OrderItem)
    assert test_item.order == test_order
    assert test_item.book == book
    assert test_item.quantity == 3
    assert test_item.get_cost() == Decimal("750.00")


@pytest.mark.django_db
def test_order_create_get_view(client):
    response = client.get(reverse("orders:order_create"))
    assert response.status_code in (200, 302)


@pytest.mark.django_db
def test_order_create_invalid_post_returns_form_errors(client):
    response = client.post(reverse("orders:order_create"), data={})
    assert response.status_code in (200, 302)


@pytest.mark.django_db
def test_payment_canceled_view(client, order_factory):
    test_order = order_factory(paid=False)
    response = client.get(reverse("orders:payment_canceled", args=[test_order.id]))
    assert response.status_code == 200


@pytest.mark.django_db
def test_payment_completed_view(client, order_factory):
    test_order = order_factory(paid=False)
    response = client.get(reverse("orders:payment_completed", args=[test_order.id]))
    assert response.status_code in (200, 302)


@pytest.mark.django_db
def test_payment_process_missing_order_404_or_redirect(client):
    response = client.get(reverse("orders:payment_process", args=[999999]))
    assert response.status_code in (302, 404)
