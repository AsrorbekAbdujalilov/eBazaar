from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Address, OTPCode, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("phone", "name", "role", "language", "is_active")
    list_filter = ("role", "is_active")
    search_fields = ("phone", "name")
    ordering = ("-date_joined",)
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Profile", {"fields": ("name", "role", "language")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("phone", "role", "password1", "password2")}),)


admin.site.register(Address)
admin.site.register(OTPCode)
