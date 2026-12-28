import os
from urllib.parse import urlparse

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.files.storage import FileSystemStorage, default_storage
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.cache import never_cache

from .models import UploadedFile

INLINE_TYPES = {".jpg", ".jpeg", ".png", ".webp"}


def _legacy_name(url):
    """Storage name for uploads saved before files used the `file` field."""
    bucket = f"{settings.AWS_S3_ENDPOINT_URL}/{settings.AWS_STORAGE_BUCKET_NAME}/"
    if settings.AWS_STORAGE_BUCKET_NAME and url.startswith(bucket):
        return url[len(bucket):]
    path = urlparse(url).path
    if url.startswith(settings.SITE_URL) and path.startswith(settings.MEDIA_URL):
        return path[len(settings.MEDIA_URL):]
    return None


@never_cache
@login_required
def file_view(request, file_id):
    """Show a photo to the request's owner and repair staff only."""
    upload = get_object_or_404(
        UploadedFile.objects.select_related("repair_request"), pk=file_id
    )
    user = request.user
    if not (
        upload.repair_request.user_id == user.pk
        or user.is_repair_staff
        or user.is_superuser
    ):
        raise Http404

    name = upload.file.name or _legacy_name(upload.file_url or "")
    if not name:
        if upload.file_url:
            return redirect(upload.file_url)
        raise Http404

    if not isinstance(default_storage, FileSystemStorage):
        return redirect(default_storage.url(name))  # short-lived signed link

    try:
        handle = default_storage.open(name, "rb")
    except FileNotFoundError:
        raise Http404
    return FileResponse(
        handle,
        filename=os.path.basename(name),
        as_attachment=os.path.splitext(name)[1].lower() not in INLINE_TYPES,
    )
