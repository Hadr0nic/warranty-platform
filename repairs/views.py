import logging

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.db import transaction
from django.shortcuts import redirect, render

from files.models import UploadedFile
from files.utils import upload_to_arvan

from .forms import RepairRequestForm
from .models import ProductCategory

logger = logging.getLogger(__name__)


def _save_request(user, form):
    """Save the request and its photos together: all of it, or none."""
    with transaction.atomic():
        repair = form.save(commit=False)
        repair.user = user
        repair.save()

        for field, folder in (("warranty_card", "warranty"), ("damage_picture", "damage")):
            photo = form.cleaned_data.get(field)
            if not photo:
                continue
            photo.seek(0)  # validation has already read the file
            UploadedFile.objects.create(
                user=user,
                repair_request=repair,
                file_type=UploadedFile.IMAGE,
                file_url=upload_to_arvan(photo, folder=folder),
            )


def repair_create(request):
    form = RepairRequestForm()

    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.error(request, "Log in to send a repair request.")
            return redirect_to_login(request.path)
        if not request.user.is_customer:
            messages.error(request, "Only customer accounts can send repair requests.")
            return redirect("repair_create")

        form = RepairRequestForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                _save_request(request.user, form)
            except Exception:
                logger.exception("Repair request from user %s failed", request.user.pk)
                messages.error(
                    request, "We couldn't upload your photos. Please try again."
                )
            else:
                messages.success(request, "Your repair request has been sent.")
                return redirect("dashboard")
        else:
            for name, errors in form.errors.items():
                label = form.fields[name].label if name in form.fields else None
                for error in errors:
                    messages.error(request, f"{label or name.title()}: {error}")

    context = {"form": form, "categories": ProductCategory.objects.order_by("name")}
    return render(request, "create.html", context)
