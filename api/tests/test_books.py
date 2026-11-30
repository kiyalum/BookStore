from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from store.models import Book, Category
from .base import BaseBookStoreAPITestCase


class BookAPITests(BaseBookStoreAPITestCase):
    def test_books_list_shows_only_active_for_public(self):
        url = reverse('api:book-list')
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        titles = [item['title'] for item in res.data['results']]
        self.assertIn('Dune', titles)
        self.assertNotIn('Archived Book', titles)

    def test_books_pagination_page_size_20(self):
        for i in range(25):
            Book.objects.create(
                title=f"Book #{i}",
                author="Author",
                price=Decimal("50.00"),
                stock=3,
                is_active=True,
                category=self.cat_sci,
            )
        url = reverse('api:book-list')
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['results']), 20)
        self.assertIsNotNone(res.data['next'])

    def test_books_filter_by_price_range_and_in_stock(self):
        url = reverse('api:book-list')
        res = self.client.get(url, {'min_price': 400, 'max_price': 500, 'in_stock': 'true'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['results']), 1)
        self.assertEqual(res.data['results'][0]['title'], 'Dune')

    def test_books_search_and_ordering(self):
        url = reverse('api:book-list')
        res = self.client.get(url, {'search': 'Asimov'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['results']), 1)
        self.assertEqual(res.data['results'][0]['title'], 'Foundation')

        res_ord = self.client.get(url, {'ordering': '-price'})
        self.assertEqual(res_ord.data['results'][0]['title'], 'Dune')

    def test_books_create_forbidden_for_anonymous(self):
        url = reverse('api:book-list')
        res = self.client.post(
            url,
            {'title': 'New Book', 'author': 'Author', 'price': '120.00', 'stock': 5},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_books_create_by_admin_with_nested_category_detail(self):
        self._auth_as(self.admin)
        url = reverse('api:book-list')
        res = self.client.post(
            url,
            {
                'title': 'Hyperion',
                'author': 'Dan Simmons',
                'price': '390.00',
                'stock': 7,
                'category': self.cat_sci.id,
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['category_detail']['name'], 'Science Fiction')

    def test_books_invalid_price_rejected(self):
        self._auth_as(self.admin)
        url = reverse('api:book-list')
        res = self.client.post(
            url,
            {'title': 'Bad Price', 'author': 'Author', 'price': '0.00', 'stock': 2},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_books_soft_delete_and_empty_category_cleanup(self):
        solo_cat = Category.objects.create(name="Lonely Genre")
        solo_book = Book.objects.create(
            title="Only One",
            author="Writer",
            price=Decimal("150.00"),
            stock=2,
            is_active=True,
            category=solo_cat,
        )
        self._auth_as(self.admin)
        url = reverse('api:book-detail', args=[solo_book.id])
        res = self.client.delete(url)
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        solo_book.refresh_from_db()
        self.assertFalse(solo_book.is_active)
        self.assertFalse(Category.objects.filter(id=solo_cat.id).exists())
