"""Record each notification, then hand it to Celery to send."""
import logging

from accounts.models import User

from .models import Notification
from .tasks import send_notification_task

logger = logging.getLogger(__name__)


def queue(notification, comment_id=None):
    """A queue or mail failure must not stop the other recipients."""
    try:
        send_notification_task.delay(notification.pk, comment_id)
    except Exception:
        logger.exception("Could not send notification %s", notification.pk)


def notify_new_comment(comment):
    """Customer comments go to repair staff; staff replies go to the customer."""
    repair = comment.repair_request
    if comment.user.is_customer:
        recipients = User.objects.filter(role__in=[User.TECHNICIAN, User.ADMIN])
    else:
        recipients = User.objects.filter(pk=repair.user_id)

    for user in (
        recipients.filter(is_active=True).exclude(email="").exclude(pk=comment.user_id)
    ):
        notification = Notification.objects.create(
            user=user,
            title=f"New comment on repair: {repair.title}"[:255],
            message=comment.content,
        )
        queue(notification, comment.pk)
