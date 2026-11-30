from django.urls import reverse
from rest_framework import status
from orders.models import Order, OrderItem
from store.models import UserCart
from .base import BaseBookStoreAPITestCase


class OrderAPITests(BaseBookStoreAPITestCase):
    def test_order_create_from_cart_and_clear_cart(self):
        self._auth_as(self.user)
        UserCart.objects.create(user=self.user, cart_data={str(self.book1.id): {'quantity': 2}})
        url = reverse('api:order-list')
        res = self.client.post(
            url,
            {
                'first_name': 'Ivan',
                'last_name': 'Petrenko',
                'email': 'reader1@example.com',
                'address': 'Khreshchatyk 1',
                'city': 'Kyiv',
                'from_cart': True,
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['status'], 'created')
        self.assertFalse(res.data['paid'])
        self.assertEqual(res.data['total_cost'], '900.00')
        self.assertEqual(len(res.data['items']), 1)

        self.book1.refresh_from_db()
        self.assertEqual(self.book1.stock, 10)
        cart = UserCart.objects.get(user=self.user)
        self.assertEqual(cart.cart_data, {})

    def test_order_create_with_explicit_items(self):
        self._auth_as(self.user)
        url = reverse('api:order-list')
        res = self.client.post(
            url,
            {
                'first_name': 'Ivan',
                'last_name': 'Petrenko',
                'email': 'reader1@example.com',
                'address': 'Khreshchatyk 1',
                'city': 'Kyiv',
                'from_cart': False,
                'items': [{'book_id': self.book1.id, 'quantity': 3}],
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['total_cost'], '1350.00')

    def test_order_list_isolated_per_user_and_full_for_admin(self):
        order_u1 = Order.objects.create(
            customer=self.user,
            first_name='Ivan',
            last_name='Petrenko',
            email=self.user.email,
            address='Addr 1',
            city='Kyiv',
        )
        OrderItem.objects.create(order=order_u1, book=self.book1, price=self.book1.price, quantity=1)

        order_u2 = Order.objects.create(
            customer=self.other_user,
            first_name='Olena',
            last_name='Koval',
            email=self.other_user.email,
            address='Addr 2',
            city='Lviv',
        )
        OrderItem.objects.create(order=order_u2, book=self.book1, price=self.book1.price, quantity=1)

        self._auth_as(self.other_user)
        res = self.client.get(reverse('api:order-list'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['results'][0]['id'], order_u2.id)

        self._auth_as(self.admin)
        res_admin = self.client.get(reverse('api:order-list'))
        self.assertEqual(res_admin.data['count'], 2)

    def test_order_retrieve_forbidden_for_other_user(self):
        order_u1 = Order.objects.create(
            customer=self.user,
            first_name='Ivan',
            last_name='Petrenko',
            email=self.user.email,
            address='Addr 1',
            city='Kyiv',
        )
        self._auth_as(self.other_user)
        res = self.client.get(reverse('api:order-detail', args=[order_u1.id]))
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_order_mark_paid_decrements_book_stock(self):
        order = Order.objects.create(
            customer=self.user,
            first_name='Ivan',
            last_name='Petrenko',
            email=self.user.email,
            address='Addr 1',
            city='Kyiv',
        )
        OrderItem.objects.create(order=order, book=self.book1, price=self.book1.price, quantity=4)

        self._auth_as(self.user)
        url = reverse('api:order-mark-paid', args=[order.id])
        res = self.client.post(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['paid'])
        self.assertEqual(res.data['status'], 'paid')

        self.book1.refresh_from_db()
        self.assertEqual(self.book1.stock, 6)

    def test_order_cancel_action(self):
        order = Order.objects.create(
            customer=self.user,
            first_name='Ivan',
            last_name='Petrenko',
            email=self.user.email,
            address='Addr 1',
            city='Kyiv',
        )
        self._auth_as(self.user)
        url = reverse('api:order-cancel', args=[order.id])
        res = self.client.post(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['status'], 'canceled')
