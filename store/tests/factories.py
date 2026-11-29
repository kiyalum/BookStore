from decimal import Decimal
import factory
from django.contrib.auth.models import Permission
from django.utils.text import slugify
from store.models import Book, Category, CustomUser


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = CustomUser
        skip_postgeneration_save = True

    username = factory.Sequence(lambda n: f"user_{n}")
    email = factory.Sequence(lambda n: f"user_{n}@example.com")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    phone = "+380501234567"
    address = "Yaroslaviv Val St, 1"
    city = "Kyiv"
    password = factory.PostGenerationMethodCall("set_password", "StrongPass123!")

    @factory.post_generation
    def permissions(self: CustomUser, create: bool, extracted, **_kwargs):
        if not create or not extracted:
            return
        perms = Permission.objects.filter(codename__in=extracted)
        self.user_permissions.add(*perms)


class CategoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Category

    name = factory.Sequence(lambda n: f"Category {n}")
    slug = factory.LazyAttribute(lambda obj: slugify(obj.name))


class BookFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Book

    title = factory.Sequence(lambda n: f"Book Title {n}")
    author = factory.Faker("name")
    price = Decimal("250.00")
    description = "Sample book description"
    stock = 10
    is_active = True
    category = factory.SubFactory(CategoryFactory)