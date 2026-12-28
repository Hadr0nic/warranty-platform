"""Signed, expiring, single-use links for logging in and resetting passwords."""
import hashlib

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from .models import User
from .utils import send_sms_via_smsir

TOKEN_SALT = "login-token"
PASSWORD_RESET_SALT = "password-reset"
TOKEN_MAX_AGE = 5 * 60
PASSWORD_RESET_MAX_AGE = 60 * 60
SMS_CODE_LENGTH = 6


def _stamp(user):
    """Changes when the user logs in or changes password or email, ending old links."""
    state = f"{user.pk}|{user.password}|{user.last_login}|{user.email}"
    return salted_hmac("accounts.link", state, algorithm="sha256").hexdigest()


def _make_token(user, purpose, salt):
    payload = {
        "user_id": user.pk,
        "purpose": purpose,
        "stamp": _stamp(user),
        "ts": timezone.now().timestamp(),
    }
    return signing.dumps(payload, salt=salt)


def _read_token(token, purpose, salt, max_age):
    """Return the user. Raises SignatureExpired or BadSignature."""
    data = signing.loads(token, salt=salt, max_age=max_age)
    user = User.objects.filter(pk=data.get("user_id"), is_active=True).first()
    if (
        user is None
        or data.get("purpose") != purpose
        or not constant_time_compare(data.get("stamp", ""), _stamp(user))
    ):
        raise signing.BadSignature("This link has already been used or is not valid.")
    return user


def generate_signed_login_token(user, purpose="login"):
    return _make_token(user, purpose, TOKEN_SALT)


def read_login_token(token):
    return _read_token(token, "login", TOKEN_SALT, TOKEN_MAX_AGE)


def generate_password_reset_token(user):
    return _make_token(user, "reset", PASSWORD_RESET_SALT)


def read_password_reset_token(token):
    return _read_token(token, "reset", PASSWORD_RESET_SALT, PASSWORD_RESET_MAX_AGE)


def _send_link(user, url_name, token, subject, intro, minutes):
    url = settings.SITE_URL + reverse(url_name, args=[token])
    send_mail(
        subject=f"{subject} | {settings.SITE_NAME}",
        message=(
            f"Hello {user.get_full_name() or user.username},\n\n"
            f"{intro}\n{url}\n\n"
            f"The link works once and expires in {minutes} minutes. "
            "If you didn't ask for it, you can ignore this email.\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )


def send_email_token(user, purpose="login"):
    if user.is_active:
        _send_link(
            user, "token_login", generate_signed_login_token(user, purpose),
            "Your login link", "Open this link to log in:", TOKEN_MAX_AGE // 60,
        )


def send_password_reset_email(user):
    if user.is_active:
        _send_link(
            user, "reset_password", generate_password_reset_token(user),
            "Reset your password", "Open this link to choose a new password:",
            PASSWORD_RESET_MAX_AGE // 60,
        )


# SMS login is parked for now; kept so the current views still import.
def token_to_sms_code(token):
    return hashlib.sha256(token.encode()).hexdigest()[:SMS_CODE_LENGTH].upper()


def send_sms_token(user, phone_number, purpose="login"):
    token = generate_signed_login_token(user, purpose)
    send_sms_via_smsir(
        mobile=phone_number,
        template_id=settings.SMSIR_TEMPLATE_ID,
        parameters=[{"name": "code", "value": token_to_sms_code(token)}],
        api_key=settings.SMSIR_API_KEY,
    )
    return token
