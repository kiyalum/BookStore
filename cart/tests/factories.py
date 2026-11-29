import factory
from store.tests.factories import UserFactory
from store.models import UserCart


class UserCartFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = UserCart
        skip_postgeneration_save = True

    user = factory.SubFactory(UserFactory)
    cart_data = factory.LazyFunction(dict)

    @factory.post_generation
    def items(self: UserCart, create: bool, extracted, **_kwargs):
        """
        Expects a list of tuples [(book, quantity), ...] or a dictionary {book_id: quantity}.
        Example: UserCartFactory(items=[(book1, 2), (book2, 1)])
        """
        if not create or not extracted:
            return

        data: dict = dict(self.cart_data or {})

        if isinstance(extracted, dict):
            for book_id, qty in extracted.items():
                data[str(book_id)] = {
                    "quantity": qty,
                }
        else:
            for book, qty in extracted:
                data[str(book.id)] = {
                    "quantity": qty,
                    "price": str(book.price),
                }

        self.cart_data = data
        self.save()