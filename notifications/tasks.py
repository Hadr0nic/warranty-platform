from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from comments.models import Comment

from .models import Notification


@shared_task(bind=True, max_retries=3)
def send_notification_task(self, notification_id, comment_id=None):
    notification = Notification.objects.select_related("user").filter(
        pk=notification_id
    ).first()
    if notification is None or notification.notif_status == Notification.SENT:
        return

    user = notification.user
    email = EmailMultiAlternatives(
        subject=" ".join(notification.title.split()),  # no line breaks in headers
        body=notification.message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )

    comment = (
        Comment.objects.select_related("user", "repair_request")
        .filter(pk=comment_id)
        .first()
    )
    if comment:
        path = (
            reverse("admin:repairs_repairrequest_change", args=[comment.repair_request_id])
            if user.is_repair_staff
            else reverse("dashboard")
        )
        context = {
            "recipient": user,
            "comment": comment,
            "repair": comment.repair_request,
            "link": settings.SITE_URL + path,
            "site_name": settings.SITE_NAME,
        }
        email.body = render_to_string("notifications/email/new_comment.txt", context)
        email.attach_alternative(
            render_to_string("notifications/email/new_comment.html", context),
            "text/html",
        )

    try:
        email.send(fail_silently=False)
    except Exception as exc:
        notification.notif_status = Notification.FAILED
        notification.save(update_fields=["notif_status"])
        raise self.retry(exc=exc, countdown=60 * 2**self.request.retries)

    notification.notif_status = Notification.SENT
    notification.sent_at = timezone.now()
    notification.save(update_fields=["notif_status", "sent_at"])
