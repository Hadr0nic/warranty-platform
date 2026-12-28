from django.contrib import admin
from django.db import transaction

from .models import Notification
from .services import queue


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """A log of what was sent. Adding one emails it; existing ones can't be edited."""

    list_display = ("title", "user", "notif_type", "notif_status", "sent_at", "created_date")
    list_filter = ("notif_type", "notif_status")
    search_fields = ("title", "message", "user__username", "user__email")
    fields = ("user", "title", "message", "notif_type", "notif_status", "sent_at")
    readonly_fields = ("notif_status", "sent_at")

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "notif_type":
            kwargs["choices"] = [(Notification.EMAIL, "Email")]  # SMS is parked
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        transaction.on_commit(lambda: queue(obj))

    def has_add_permission(self, request):
        return request.user.is_repair_staff

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_repair_staff
