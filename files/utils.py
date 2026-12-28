import os
import uuid

import boto3
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.storage import default_storage


def upload_to_arvan(file_obj, folder="uploads"):
    """Store a photo and return its URL.

    Without a bucket configured, development saves to MEDIA_ROOT instead.
    """
    ext = os.path.splitext(file_obj.name)[1].lower()
    name = f"{folder}/{uuid.uuid4()}{ext}"

    if not settings.AWS_STORAGE_BUCKET_NAME:
        if not settings.DEBUG:
            raise ImproperlyConfigured("Set the AWS_ storage values in production.")
        saved = default_storage.save(name, file_obj)
        return f"{settings.SITE_URL}{default_storage.url(saved)}"

    s3 = boto3.client(
        "s3",
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        endpoint_url=settings.AWS_S3_ENDPOINT_URL,
        region_name=settings.AWS_S3_REGION_NAME,
    )
    s3.upload_fileobj(
        file_obj,
        settings.AWS_STORAGE_BUCKET_NAME,
        name,
        ExtraArgs={"ContentType": file_obj.content_type, "ACL": "public-read"},
    )
    return f"{settings.AWS_S3_ENDPOINT_URL}/{settings.AWS_STORAGE_BUCKET_NAME}/{name}"
