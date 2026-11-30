from django.urls import reverse
from rest_framework import status
from .base import BaseBookStoreAPITestCase


class DocsAPITests(BaseBookStoreAPITestCase):
    def test_openapi_schema_accessible(self):
        url = reverse('api:schema')
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_swagger_ui_accessible(self):
        url = reverse('api:swagger-ui')
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
