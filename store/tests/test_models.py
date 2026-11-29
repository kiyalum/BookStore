from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from store.models import Book, Category

User = get_user_model()


@pytest.mark.django_db
class TestBookModel:
    def test_book_creation_and_defaults(self):
        # Generated with AI, reviewed and modified
        book = Book.objects.create(
            title="Clean Code",
            author="Robert C. Martin",
            price=Decimal("450.00"),
        )
        assert book.id is not None
        assert book.title == "Clean Code"
        assert book.author == "Robert C. Martin"
        assert book.price == Decimal("450.00")
        assert book.description == ""
        assert book.stock == 0
        assert book.is_active is True
        assert book.category is None

    def test_book_str_and_category_relation(self):
        # Generated with AI, reviewed and modified
        category = Category.objects.create(name="Programming")
        book = Book.objects.create(
            title="Fluent Python",
            author="Luciano Ramalho",
            price=Decimal("799.50"),
            stock=5,
            category=category,
        )
        assert str(book) == "Fluent Python by Luciano Ramalho"
        assert book.category == category
        assert book in category.books.all()

    def test_book_ordering_by_title(self):
        # Generated with AI, reviewed and modified
        book_b = Book.objects.create(title="Beta Book", author="Author", price=Decimal("100.00"))
        book_a = Book.objects.create(title="Alpha Book", author="Author", price=Decimal("120.00"))
        titles = list(Book.objects.values_list("title", flat=True))
        assert titles.index("Alpha Book") < titles.index("Beta Book")
        assert book_a.id != book_b.id


@pytest.mark.django_db
class TestCustomUserModel:
    def test_custom_user_creation_and_str(self):
        # Generated with AI, reviewed and modified
        user = User.objects.create_user(
            username="taras_u",
            email="taras@example.com",
            password="securepassword123",
            first_name="Taras",
            last_name="Shevchenko",
            phone="+380501234567",
            address="Tarasa Hill 1",
            city="Kaniv",
        )
        assert user.email == "taras@example.com"
        assert user.phone == "+380501234567"
        assert user.address == "Tarasa Hill 1"
        assert user.city == "Kaniv"
        assert user.created_at is not None
        assert str(user) == "taras@example.com"
        assert User.USERNAME_FIELD == "email"
