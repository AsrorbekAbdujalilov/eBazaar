from django_filters import rest_framework as filters
from rest_framework import viewsets

from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer


class ProductFilter(filters.FilterSet):
    category = filters.NumberFilter(field_name="category_id")

    class Meta:
        model = Product
        fields = ["category"]


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    pagination_class = None


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.filter(is_active=True, category__is_active=True).select_related("category")
    serializer_class = ProductSerializer
    filterset_class = ProductFilter
    search_fields = ["name_uz", "name_ru", "name_en"]
    ordering_fields = ["price", "name", "created_at"]
