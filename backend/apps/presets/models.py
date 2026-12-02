from decimal import Decimal

from django.conf import settings
from django.db import models


class Preset(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="presets")
    name = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class PresetItem(models.Model):
    preset = models.ForeignKey(Preset, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=8, decimal_places=3, default=Decimal("1"))

    class Meta:
        unique_together = [("preset", "product")]
        ordering = ["id"]
