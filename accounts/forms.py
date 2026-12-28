from django.contrib.auth.forms import UserCreationForm

from .models import User


class SignupForm(UserCreationForm):
    """Public signup. Role is never a field, so new accounts are always customers."""

    class Meta:
        model = User
        fields = ("username", "email", "phone")
