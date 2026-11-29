import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_add_book_to_cart_and_view_detail(client, book):
    add_url = reverse("cart:cart_add", args=[book.id])
    response = client.post(add_url, {"quantity": 2, "override_quantity": False})
    assert response.status_code in (200, 302)

    detail_url = reverse("cart:cart_detail")
    detail_response = client.get(detail_url)
    assert detail_response.status_code == 200
    assert book.title in detail_response.content.decode()


@pytest.mark.django_db
def test_remove_book_from_cart(client, book):
    add_url = reverse("cart:cart_add", args=[book.id])
    client.post(add_url, {"quantity": 1})

    remove_url = reverse("cart:cart_remove", args=[book.id])
    response = client.post(remove_url)
    assert response.status_code in (200, 302)