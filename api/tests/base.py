import json
from decimal import Decimal
from typing import cast
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from store.models import Book, Category

User = get_user_model()


class BaseBookStoreAPITestCase(APITestCase):
    client: APIClient

    def setUp(self):
        self.api_client = cast(APIClient, self.client)

        self.password = "StrongPass123!"
        self.user = User.objects.create_user(
            username="reader1",
            email="reader1@example.com",
            password=self.password,
            first_name="Ivan",
            last_name="Petrenko",
            address="Khreshchatyk 1",
            city="Kyiv",
        )
        self.other_user = User.objects.create_user(
            username="reader2",
            email="reader2@example.com",
            password=self.password,
            first_name="Olena",
            last_name="Koval",
        )
        self.admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password=self.password,
            first_name="Admin",
            last_name="User",
        )

        self.cat_sci = Category.objects.create(name="Science Fiction")
        self.cat_hist = Category.objects.create(name="History")

        self.book1 = Book.objects.create(
            title="Dune",
            author="Frank Herbert",
            price=Decimal("450.00"),
            description="Classic sci-fi novel",
            stock=10,
            is_active=True,
            category=self.cat_sci,
        )
        self.book2 = Book.objects.create(
            title="Foundation",
            author="Isaac Asimov",
            price=Decimal("320.00"),
            description="Galactic empire",
            stock=0,
            is_active=True,
            category=self.cat_sci,
        )
        self.inactive_book = Book.objects.create(
            title="Archived Book",
            author="Unknown",
            price=Decimal("100.00"),
            stock=5,
            is_active=False,
            category=self.cat_hist,
        )

    def _auth_as(self, user):
        obtain_url = reverse('api:token_obtain_pair')
        res = self.api_client.post(
            obtain_url,
            {'email': user.email, 'password': self.password},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        payload = json.loads(res.content.decode('utf-8'))
        token = payload['access']
        self.api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        return payload
