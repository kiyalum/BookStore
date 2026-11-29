import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_integration_browse_catalog_add_to_cart_and_open_checkout(client, book):
    list_resp = client.get(reverse("store:book_list"))
    assert list_resp.status_code == 200
    assert book.title in list_resp.content.decode()

    add_resp = client.post(
        reverse("cart:cart_add", args=[book.id]),
        {"quantity": 2, "override_quantity": False},
    )
    assert add_resp.status_code in (200, 302)

    cart_resp = client.get(reverse("cart:cart_detail"))
    assert cart_resp.status_code == 200
    assert book.title in cart_resp.content.decode()

    checkout_resp = client.get(reverse("orders:order_create"))
    assert checkout_resp.status_code in (200, 302)


@pytest.mark.django_db
def test_integration_update_and_remove_item_in_cart(client, book_factory):
    test_b1 = book_factory(price="100.00", stock=10)
    test_b2 = book_factory(price="200.00", stock=10)

    client.post(reverse("cart:cart_add", args=[test_b1.id]), {"quantity": 1, "override_quantity": False})
    client.post(reverse("cart:cart_add", args=[test_b2.id]), {"quantity": 2, "override_quantity": False})

    upd_resp = client.post(
        reverse("cart:cart_add", args=[test_b1.id]),
        {"quantity": 3, "override_quantity": True},
    )
    assert upd_resp.status_code in (200, 302)

    rem_resp = client.post(reverse("cart:cart_remove", args=[test_b2.id]))
    assert rem_resp.status_code in (200, 302)
