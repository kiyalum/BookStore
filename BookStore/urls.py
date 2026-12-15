"""
URL configuration for BookStore project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.urls import include, path
from store import async_views
from store.views import health_check

urlpatterns = [
    path("health/", health_check, name="health_check"),
    path("i18n/", include("django.conf.urls.i18n")),
    path("api/", include(("api.urls", "api"), namespace="api")),
    path("api/async/stats/", async_views.async_catalog_stats, name="async_catalog_stats"),
    path("api/async/books/<int:book_id>/stock/", async_views.async_book_stock, name="async_book_stock"),
    path("api/async/search/", async_views.async_book_search, name="async_book_search"),
]

urlpatterns += i18n_patterns(
    path("admin/", admin.site.urls),
    path("", include("store.urls", namespace="store")),
    path("cart/", include("cart.urls", namespace="cart")),
    path("orders/", include("orders.urls", namespace="orders")),
)

if settings.DEBUG:
    import debug_toolbar
    urlpatterns = [
        path("__debug__/", include(debug_toolbar.urls)),
    ] + urlpatterns
