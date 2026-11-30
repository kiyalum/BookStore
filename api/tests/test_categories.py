from django.urls import reverse
from rest_framework import status
from store.models import Category
from .base import BaseBookStoreAPITestCase


class CategoryAPITests(BaseBookStoreAPITestCase):
    def test_categories_list_public(self):
        url = reverse('api:category-list')
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 2)

    def test_categories_create_forbidden_for_normal_user(self):
        self._auth_as(self.user)
        url = reverse('api:category-list')
        res = self.client.post(url, {'name': 'Poetry'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_categories_create_by_admin_generates_slug(self):
        self._auth_as(self.admin)
        url = reverse('api:category-list')
        res = self.client.post(url, {'name': 'Modern Fiction'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['slug'], 'modern-fiction')

    def test_categories_update_by_admin(self):
        self._auth_as(self.admin)
        url = reverse('api:category-detail', args=[self.cat_sci.id])
        res = self.client.patch(url, {'name': 'Sci-Fi & Fantasy'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['name'], 'Sci-Fi & Fantasy')

    def test_categories_delete_by_admin(self):
        self._auth_as(self.admin)
        url = reverse('api:category-detail', args=[self.cat_hist.id])
        res = self.client.delete(url)
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Category.objects.filter(id=self.cat_hist.id).exists())
