from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """Django's user admin (hashed passwords, reset form) plus our own fields."""

    list_display = ("username", "email", "phone", "role", "is_verified", "is_active")
    list_filter = ("role", "is_verified", "is_staff", "is_active")
    search_fields = ("username", "email", "phone", "first_name", "last_name")
    ordering = ("username",)
    readonly_fields = ("last_login", "date_joined", "created_date", "updated_date")

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Contact", {"fields": ("first_name", "last_name", "email", "phone")}),
        ("Role", {"fields": ("role", "is_verified")}),
        ("Permissions", {
            "classes": ("collapse",),
            "fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions"),
        }),
        ("History", {
            "classes": ("collapse",),
            "fields": ("last_login", "date_joined", "created_date", "updated_date", "google_id"),
        }),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("username", "email", "phone", "role", "usable_password", "password1", "password2"),
        }),
    )
