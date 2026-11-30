import django_filters
from orders.models import Order
from store.models import Book, Category


class BookFilter(django_filters.FilterSet):
    min_price = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='price', lookup_expr='lte')
    in_stock = django_filters.BooleanFilter(method='filter_in_stock')
    category_slug = django_filters.CharFilter(field_name='category__slug', lookup_expr='iexact')

    class Meta:
        model = Book
        fields = ['category', 'category_slug', 'author', 'is_active', 'min_price', 'max_price', 'in_stock']

    @staticmethod
    def filter_in_stock(queryset, _name, value):
        if value is True:
            return queryset.filter(stock__gt=0)
        if value is False:
            return queryset.filter(stock=0)
        return queryset


class CategoryFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(field_name='name', lookup_expr='icontains')

    class Meta:
        model = Category
        fields = ['name', 'slug']


class OrderFilter(django_filters.FilterSet):
    created_after = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')

    class Meta:
        model = Order
        fields = ['status', 'paid', 'created_after', 'created_before']
