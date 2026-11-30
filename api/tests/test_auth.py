from django.urls import reverse
from rest_framework import status
from .base import BaseBookStoreAPITestCase


class JWTAuthAPITests(BaseBookStoreAPITestCase):
    def test_jwt_obtain_token_success(self):
        url = reverse('api:token_obtain_pair')
        res = self.client.post(
            url,
            {'email': self.user.email, 'password': self.password},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data)
        self.assertIn('refresh', res.data)

    def test_jwt_obtain_token_invalid_credentials(self):
        url = reverse('api:token_obtain_pair')
        res = self.client.post(
            url,
            {'email': self.user.email, 'password': 'WrongPassword'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_jwt_refresh_token(self):
        tokens = self._auth_as(self.user)
        url = reverse('api:token_refresh')
        res = self.client.post(url, {'refresh': tokens['refresh']}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data)

    def test_jwt_verify_token(self):
        tokens = self._auth_as(self.user)
        url = reverse('api:token_verify')
        res = self.client.post(url, {'token': tokens['access']}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
