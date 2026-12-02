from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _


class Bazaar(models.Model):
    """One for now, but products/orders reference it so more can be added later."""

    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=120)
    icon = models.CharField(max_length=8, blank=True, help_text="Emoji")
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    class Unit(models.TextChoices):
        KG = "kg", _("kg")
        PIECE = "piece", _("piece")
        BUNCH = "bunch", _("bunch")
        LITER = "liter", _("liter")
        PACK = "pack", _("pack")

    bazaar = models.ForeignKey(Bazaar, on_delete=models.PROTECT, related_name="products", null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    image_url = models.URLField(blank=True)
    emoji = models.CharField(max_length=8, blank=True)
    price = models.PositiveIntegerField(help_text="UZS per unit")
    unit = models.CharField(max_length=8, choices=Unit.choices, default=Unit.KG)
    step = models.DecimalField(max_digits=8, decimal_places=3, default=Decimal("1"))
    min_qty = models.DecimalField(max_digits=8, decimal_places=3, default=Decimal("1"))
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["category__order", "name"]

    def __str__(self):
        return self.name

    def valid_quantity(self, qty: Decimal) -> bool:
        if qty < self.min_qty:
            return False
        return ((qty - self.min_qty) % self.step) == 0
