from django.db import models
from django.conf import settings
from repairs.models import RepairRequest

from PIL import Image
import os
from io import BytesIO
from uuid import uuid4
from django.core.files.base import ContentFile


User = settings.AUTH_USER_MODEL


def upload_path(instance, filename):
    """A random name per repair, so original filenames are never exposed."""
    extension = os.path.splitext(filename)[1].lower()
    return f"repairs/{instance.repair_request_id}/{uuid4().hex}{extension}"


class UploadedFile(models.Model):
    IMAGE = 'image'
    DOCUMENT = 'document'

    TYPE_CHOICES = [
        (IMAGE, 'Image'),
        (DOCUMENT, 'Document'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='uploaded_files'
    )

    repair_request = models.ForeignKey(
        RepairRequest,
        on_delete=models.CASCADE,
        related_name='files'
    )

    file_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default=IMAGE
    )

    #file_url = models.URLField()
    file = models.FileField(upload_to=upload_path, null=True, blank=True)
    file_url = models.URLField(null=True, blank=True)



    is_minified = models.BooleanField(default=False)

    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.file_type} for Repair #{self.repair_request.id}"

    def save(self, *args, **kwargs):
        """Shrink a newly uploaded image when is_minified is ticked."""
        new_upload = bool(self.file) and not self.file._committed
        if new_upload and self.is_minified and self.file_type == self.IMAGE:
            image = Image.open(self.file)
            image_format = image.format
            if image_format == "JPEG":
                image = image.convert("RGB")
            output = BytesIO()
            image.save(output, format=image_format, optimize=True, quality=60)
            self.file = ContentFile(output.getvalue(), name=self.file.name)
        super().save(*args, **kwargs)
