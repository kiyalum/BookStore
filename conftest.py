import pytest
from django.test import AsyncClient, Client
from pytest_factoryboy import register

from cart.tests.factories import UserCartFactory
from orders.tests.factories import OrderFactory, OrderItemFactory
from store.tests.factories import BookFactory, CategoryFactory, UserFactory

register(UserFactory)
register(CategoryFactory)
register(BookFactory)
register(UserCartFactory)
register(OrderFactory)
register(OrderItemFactory)


@pytest.fixture
def client() -> Client:
    """The standard Django synchronous test client."""
    return Client()


@pytest.fixture
def async_client() -> AsyncClient:
    """Asynchronous Django test client for testing async views."""
    return AsyncClient()


@pytest.fixture
def user(db, user_factory):
    """Regular authorized test user."""
    return user_factory()


@pytest.fixture
def auth_client(client: Client, user):
    """Client already logged in as a standard user."""
    client.force_login(user)
    return client


@pytest.fixture
def staff_user(db, user_factory):
    """User with staff rights (e.g. to manage the catalog)."""
    return user_factory(is_staff=True)


@pytest.fixture
def staff_client(client: Client, staff_user):
    """Client logged in as staff user."""
    client.force_login(staff_user)
    return client


@pytest.fixture
def category(db, category_factory):
    """Test book category."""
    return category_factory()


@pytest.fixture
def book(db, book_factory, category):
    """Test book with category and available stock."""
    return book_factory(category=category, stock=10)


@pytest.fixture
def user_cart(db, user_cart_factory, user):
    """Empty cart for test user."""
    return user_cart_factory(user=user)
