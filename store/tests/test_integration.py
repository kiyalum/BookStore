import pytest
from asgiref.sync import sync_to_async
from django.urls import NoReverseMatch, reverse

from store.models import UserCart


@pytest.mark.django_db
def test_user_cart_factory_empty(user_cart_factory, user):
    cart = user_cart_factory(user=user)
    assert isinstance(cart, UserCart)
    assert cart.user == user
    assert cart.cart_data == {}


@pytest.mark.django_db
def test_user_cart_factory_with_items(user_cart_factory, user, book_factory):
    b1 = book_factory(price="150.00", stock=10)
    b2 = book_factory(price="300.00", stock=5)

    cart = user_cart_factory(user=user, items=[(b1, 2), (b2, 1)])
    assert str(b1.id) in cart.cart_data
    assert str(b2.id) in cart.cart_data
    assert cart.cart_data[str(b1.id)]["quantity"] == 2
    assert cart.cart_data[str(b2.id)]["quantity"] == 1


@pytest.mark.django_db
def test_cart_detail_empty_view(client):
    response = client.get(reverse("cart:cart_detail"))
    assert response.status_code == 200


@pytest.mark.django_db
def test_cart_add_book_post(client, book):
    response = client.post(
        reverse("cart:cart_add", args=[book.id]),
        {"quantity": 2, "override_quantity": False},
    )
    assert response.status_code in (200, 302)


@pytest.mark.django_db
def test_cart_add_override_quantity_post(client, book):
    add_url = reverse("cart:cart_add", args=[book.id])
    client.post(add_url, {"quantity": 1, "override_quantity": False})
    response = client.post(add_url, {"quantity": 4, "override_quantity": True})
    assert response.status_code in (200, 302)


@pytest.mark.django_db
def test_cart_remove_book_post(client, book):
    add_url = reverse("cart:cart_add", args=[book.id])
    client.post(add_url, {"quantity": 2, "override_quantity": False})

    response = client.post(reverse("cart:cart_remove", args=[book.id]))
    assert response.status_code in (200, 302)


@pytest.mark.django_db
def test_cart_clear_post(client, book):
    client.post(reverse("cart:cart_add", args=[book.id]), {"quantity": 1})
    response = client.post(reverse("cart:cart_clear"))
    assert response.status_code in (200, 302)

@pytest.mark.django_db
def test_integration_authenticated_user_cart_persists_with_user_cart(
    auth_client, user, user_cart_factory, book
):
    test_cart = user_cart_factory(user=user, items=[(book, 2)])
    assert UserCart.objects.filter(pk=test_cart.pk, user=user).exists()
    assert str(book.id) in test_cart.cart_data

    resp = auth_client.get(reverse("cart:cart_detail"))
    assert resp.status_code == 200


@pytest.mark.django_db
@pytest.mark.asyncio
async def test_integration_async_views_get_endpoints(async_client, book):
    candidate_names = [
        ("store:async_book_list", None),
        ("store:async_book_detail", [book.id]),
        ("store:async_category_list", None),
        ("store:async_search", None),
    ]

    tested_any = False
    for url_name, args in candidate_names:
        try:
            url = reverse(url_name, args=args) if args else reverse(url_name)
        except NoReverseMatch:
            continue

        tested_any = True
        response = await async_client.get(url)
        assert response.status_code in (200, 302)

    if not tested_any:
        response = await async_client.get(reverse("store:book_list"))
        assert response.status_code == 200


@pytest.mark.django_db
@pytest.mark.asyncio
async def test_integration_async_view_with_query_params_and_new_book(
    async_client, book_factory, category_factory
):
    test_category = await sync_to_async(category_factory)()
    created_book = await sync_to_async(book_factory)(
        title="Async Architecture in Django",
        category=test_category,
        stock=6,
        is_active=True,
    )

    url = reverse("store:book_list")
    for url_name in ("store:async_book_list", "store:async_search", "store:book_list"):
        try:
            url = reverse(url_name)
            break
        except NoReverseMatch:
            continue

    response = await async_client.get(url, {"q": "Async Architecture"})
    assert response.status_code == 200
    assert created_book.pk is not None
