import re

from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower

# Persian and Arabic-Indic digits become 0-9
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "0123456789" * 2)

phone_validator = RegexValidator(
    r"^\+?\d{8,15}$", "Enter a phone number with 8 to 15 digits."
)


def normalize_phone(value):
    """Strip formatting so one number is always stored the same way."""
    if not value:
        return None
    value = re.sub(r"[\s\-().]", "", value.translate(_DIGITS))
    if value.startswith("00"):
        value = "+" + value[2:]
    return value or None


class UserManager(DjangoUserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", User.ADMIN)
        extra_fields.setdefault("is_verified", True)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        TECHNICIAN = "technician", "Technician"
        ADMIN = "admin", "Admin"
        MESSENGER = "messenger", "Messenger admin"

    CUSTOMER = Role.CUSTOMER
    TECHNICIAN = Role.TECHNICIAN
    ADMIN = Role.ADMIN
    MESSENGER = Role.MESSENGER

    email = models.EmailField(unique=True)
    phone = models.CharField(
        max_length=20, null=True, blank=True, validators=[phone_validator]
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    is_verified = models.BooleanField(default=False)
    google_id = models.CharField(max_length=255, null=True, blank=True)

    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    objects = UserManager()

    REQUIRED_FIELDS = ["email"]

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                name="accounts_user_email_ci_unique",
                violation_error_message="An account with this email already exists.",
            ),
            models.UniqueConstraint(
                fields=["phone"],
                name="accounts_user_phone_unique",
                violation_error_message="An account with this phone number already exists.",
            ),
        ]

    @property
    def is_customer(self):
        return self.role == self.Role.CUSTOMER

    @property
    def is_repair_staff(self):
        return self.role in (self.Role.TECHNICIAN, self.Role.ADMIN)

    @property
    def is_messenger(self):
        return self.role == self.Role.MESSENGER

    def _normalize_contacts(self):
        self.email = (self.email or "").strip().lower()
        self.phone = normalize_phone(self.phone)

    def clean_fields(self, exclude=None):
        self._normalize_contacts()
        super().clean_fields(exclude=exclude)

    def save(self, *args, **kwargs):
        self._normalize_contacts()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username
