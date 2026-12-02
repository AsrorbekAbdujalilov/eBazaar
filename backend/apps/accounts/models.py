from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, phone, password, **extra):
        if not phone:
            raise ValueError("Phone is required")
        user = self.model(phone=phone, **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, phone, password=None, **extra):
        extra.setdefault("role", User.Role.CUSTOMER)
        return self._create(phone, password, **extra)

    def create_superuser(self, phone, password=None, **extra):
        extra.setdefault("role", User.Role.ADMIN)
        extra["is_staff"] = True
        extra["is_superuser"] = True
        return self._create(phone, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        CUSTOMER = "customer", _("Customer")
        COLLECTOR = "collector", _("Collector")
        COURIER = "courier", _("Courier")
        ADMIN = "admin", _("Admin")

    class Language(models.TextChoices):
        UZ = "uz", "Oʻzbekcha"
        RU = "ru", "Русский"
        EN = "en", "English"

    phone = models.CharField(max_length=16, unique=True)  # +998901234567
    name = models.CharField(max_length=120, blank=True)
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.CUSTOMER)
    language = models.CharField(max_length=2, choices=Language.choices, default=Language.UZ)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()
    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS: list = []

    def __str__(self):
        return self.phone


class OTPCode(models.Model):
    phone = models.CharField(max_length=16, db_index=True)
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]


class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    title = models.CharField(max_length=60, blank=True)  # "Home", "Office"
    city = models.CharField(max_length=80, default="Toshkent")
    street = models.CharField(max_length=200)
    house = models.CharField(max_length=30, blank=True)
    apartment = models.CharField(max_length=30, blank=True)
    entrance = models.CharField(max_length=30, blank=True)
    floor = models.CharField(max_length=30, blank=True)
    landmark = models.CharField(max_length=200, blank=True)
    lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]

    def __str__(self):
        return f"{self.street} {self.house}".strip()

    def one_line(self):
        parts = [self.city, self.street, self.house]
        s = ", ".join(p for p in parts if p)
        extra = []
        if self.apartment:
            extra.append(f"kv. {self.apartment}")
        if self.entrance:
            extra.append(f"pod. {self.entrance}")
        if self.floor:
            extra.append(f"{self.floor}-qavat")
        return s + (" (" + ", ".join(extra) + ")" if extra else "")
