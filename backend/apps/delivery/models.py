from django.db import models


class DeliverySettings(models.Model):
    """Singleton (pk=1) edited in Django admin."""

    open_hour = models.PositiveSmallIntegerField(default=9, help_text="First slot starts at this hour (Asia/Tashkent)")
    close_hour = models.PositiveSmallIntegerField(default=21, help_text="Last slot ends at this hour")
    slot_capacity = models.PositiveSmallIntegerField(default=10, help_text="Max orders per 1-hour slot")
    lead_time_hours = models.PositiveSmallIntegerField(default=2)
    days_ahead = models.PositiveSmallIntegerField(default=3, help_text="How many days ahead customers can book")
    min_order_amount = models.PositiveIntegerField(default=30000, help_text="UZS")
    delivery_fee = models.PositiveIntegerField(default=0, help_text="UZS")

    class Meta:
        verbose_name_plural = "delivery settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _c = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "Delivery settings"
