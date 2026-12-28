import logging

from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import SetPasswordForm
from django.core import signing
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters

from repairs.models import RepairRequest

from .forms import SignupForm
from .helpers import (
    read_login_token,
    read_password_reset_token,
    send_email_token,
    send_password_reset_email,
)
from .models import User

logger = logging.getLogger(__name__)


@login_required
def dashboard(request):
    repairs = (
        RepairRequest.objects.filter(user=request.user)
        .select_related("product_category")
        .prefetch_related("files", "comments__user")
    )
    return render(request, "dashboard/dashboard.html", {"repairs": repairs})


def _find_user(identifier):
    if not identifier:
        return None
    return (
        User.objects.filter(username=identifier).first()
        or User.objects.filter(email__iexact=identifier).first()
    )


def _send_quietly(sender, user):
    """A mail failure is logged, so the page looks the same for every address."""
    if user:
        try:
            sender(user)
        except Exception:
            logger.exception("Could not email user %s", user.pk)


def _after_login(request):
    target = request.GET.get("next", "")
    if url_has_allowed_host_and_scheme(
        target, {request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(target)
    return redirect("dashboard")


@sensitive_post_parameters("password")
@never_cache
def request_login(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        if request.POST.get("method") == "password":
            identifier = request.POST.get("username", "").strip()
            found = _find_user(identifier)
            user = authenticate(
                request,
                username=found.username if found else identifier,
                password=request.POST.get("password", ""),
            )
            if user:
                login(request, user)
                return _after_login(request)
            messages.error(request, "Wrong username or password.")
        else:
            identifier = request.POST.get("identifier", "").strip()
            _send_quietly(send_email_token, _find_user(identifier))
            messages.success(
                request, "If that account exists, we've emailed it a login link."
            )
        return redirect(request.get_full_path())

    return render(request, "accounts/login.html")


@never_cache
def token_login(request, token):
    # Opening the link only shows a button, so mail scanners can't use it up.
    try:
        user = read_login_token(token)
    except signing.SignatureExpired:
        return render(request, "accounts/token_expired.html")
    except signing.BadSignature:
        return render(request, "accounts/token_invalid.html")

    if request.method != "POST":
        return render(request, "accounts/token_confirm.html", {"account": user})

    if not user.is_verified:
        user.is_verified = True
        user.save(update_fields=["is_verified", "updated_date"])
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return redirect("dashboard")


@sensitive_post_parameters("password1", "password2")
def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save(), backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, "Your account is ready.")
        return redirect("dashboard")
    return render(request, "accounts/signup.html", {"form": form})


def request_password_reset(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        user = User.objects.filter(email__iexact=email).first() if email else None
        _send_quietly(send_password_reset_email, user)
        messages.success(
            request, "If an account uses that email, we've sent it a reset link."
        )
        return redirect("login")
    return render(request, "accounts/request_password_reset.html")


@sensitive_post_parameters("password", "confirm_password")
@never_cache
def reset_password(request, token):
    try:
        user = read_password_reset_token(token)
    except signing.SignatureExpired:
        return render(request, "accounts/token_expired.html")
    except signing.BadSignature:
        return render(request, "accounts/token_invalid.html")

    if request.method == "POST":
        form = SetPasswordForm(
            user,
            {
                "new_password1": request.POST.get("password", ""),
                "new_password2": request.POST.get("confirm_password", ""),
            },
        )
        if form.is_valid():
            form.save()
            messages.success(request, "Password changed. You can log in now.")
            return redirect("login")
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect(request.path)

    return render(request, "accounts/reset_password.html")
