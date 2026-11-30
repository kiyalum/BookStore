from django.urls import reverse
from rest_framework import status
from store.models import UserCart
from .base import BaseBookStoreAPITestCase


class CartAPITests(BaseBookStoreAPITestCase):
    def test_cart_requires_authentication(self):
        url = reverse('api:cart-list')
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cart_add_item_and_calculate_totals(self):
        self._auth_as(self.user)
        url = reverse('api:cart-add-item')
        res = self.client.post(url, {'book_id': self.book1.id, 'quantity': 2}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['total_items'], 2)
        self.assertEqual(res.data['total_price'], '900.00')

    def test_cart_add_item_exceeding_stock_fails(self):
        self._auth_as(self.user)
        url = reverse('api:cart-add-item')
        res = self.client.post(url, {'book_id': self.book1.id, 'quantity': 99}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cart_override_quantity(self):
        self._auth_as(self.user)
        url = reverse('api:cart-add-item')
        self.client.post(url, {'book_id': self.book1.id, 'quantity': 4}, format='json')
        res = self.client.post(
            url,
            {'book_id': self.book1.id, 'quantity': 1, 'override': True},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['total_items'], 1)

    def test_cart_remove_item(self):
        self._auth_as(self.user)
        UserCart.objects.create(user=self.user, cart_data={str(self.book1.id): {'quantity': 2}})
        url = reverse('api:cart-remove-item', args=[self.book1.id])
        res = self.client.delete(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['total_items'], 0)

    def test_cart_clear(self):
        self._auth_as(self.user)
        UserCart.objects.create(user=self.user, cart_data={str(self.book1.id): {'quantity': 2}})
        url = reverse('api:cart-clear')
        res = self.client.post(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['cart_data'], {})
