import pytest
from django.urls import reverse
from django.utils import translation
from django.utils.text import slugify

from store.models import CustomUser


@pytest.mark.django_db
def test_custom_user_creation_and_str(user_factory):
    test_user = user_factory(username="reader1", email="reader1@example.com")
    assert test_user.pk is not None
    assert test_user.email == "reader1@example.com"
    assert isinstance(test_user, CustomUser)


@pytest.mark.django_db
def test_category_model_and_str(category_factory):
    test_category = category_factory(name="Science Fiction", slug="science-fiction")
    assert test_category.pk is not None
    assert test_category.slug == slugify(test_category.name)
    assert str(test_category) == "Science Fiction"


@pytest.mark.django_db
def test_book_model_fields_and_str(book_factory, category):
    test_book = book_factory(title="Dune", author="Frank Herbert", category=category, stock=7)
    assert test_book.pk is not None
    assert test_book.category == category
    assert test_book.stock == 7
    assert str(test_book) == "Dune by Frank Herbert"


@pytest.mark.django_db
def test_book_list_view_status_and_content(client, book):
    url = reverse("store:book_list")
    response = client.get(url)
    assert response.status_code == 200
    assert book.title in response.content.decode()


@pytest.mark.django_db
def test_book_list_search_and_category_filter(client, book_factory, category_factory):
    test_cat_uk = category_factory(name="Українська проза", slug="ukr-prose")
    test_cat_en = category_factory(name="Python", slug="python")

    test_target = book_factory(title="Django 6 Async Guide", category=test_cat_en, stock=5)
    test_other = book_factory(title="Кобзар", category=test_cat_uk, stock=5)

    url = reverse("store:book_list")
    response = client.get(url, {"q": "Django", "category": test_cat_en.id})
    html = response.content.decode()

    assert response.status_code == 200
    assert test_target.title in html
    assert test_other.title not in html


@pytest.mark.django_db
def test_book_detail_view_returns_200_and_404(client, book):
    ok_resp = client.get(reverse("store:book_detail", args=[book.id]))
    assert ok_resp.status_code == 200
    assert book.title in ok_resp.content.decode()

    missing_resp = client.get(reverse("store:book_detail", args=[999999]))
    assert missing_resp.status_code == 404


@pytest.mark.django_db
def test_i18n_ukrainian_translation_active(client, book):
    with translation.override("uk"):
        response = client.get(reverse("store:book_list"))
        assert response.status_code == 200
        assert translation.get_language() == "uk"


@pytest.mark.django_db
def test_i18n_english_translation_active(client, book):
    with translation.override("en"):
        response = client.get(reverse("store:book_list"))
        assert response.status_code == 200
        assert translation.get_language() == "en"
