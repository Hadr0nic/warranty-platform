from django import forms
from django.core.validators import FileExtensionValidator

from .models import RepairRequest

MAX_PHOTO_MB = 8


class PhotoField(forms.ImageField):
    """A real JPG, PNG or WebP image within the size limit."""

    default_validators = [FileExtensionValidator(["jpg", "jpeg", "png", "webp"])]

    def clean(self, data, initial=None):
        if data and data.size > MAX_PHOTO_MB * 1024 * 1024:
            raise forms.ValidationError(f"Use a photo under {MAX_PHOTO_MB} MB.")
        return super().clean(data, initial)


class RepairRequestForm(forms.ModelForm):
    damage_picture = PhotoField(label="Damage photo", required=False)
    warranty_card = PhotoField(label="Warranty card photo")

    class Meta:
        model = RepairRequest
        fields = ("title", "description", "product_category", "address")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product_category"].required = True
        self.fields["product_category"].label = "Product category"
