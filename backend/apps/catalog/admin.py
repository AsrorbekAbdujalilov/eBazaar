from django.contrib import admin
from modeltranslation.admin import TranslationAdmin

from .models import Bazaar, Category, Product


@admin.register(Category)
class CategoryAdmin(TranslationAdmin):
    list_display = ("name", "icon", "order", "is_active")
    list_editable = ("order", "is_active")


@admin.register(Product)
class ProductAdmin(TranslationAdmin):
    list_display = ("name", "category", "price", "unit", "step", "min_qty", "is_active")
    list_filter = ("category", "is_active", "unit")
    list_editable = ("price", "is_active")
    search_fields = ("name_uz", "name_ru", "name_en")


admin.site.register(Bazaar)
