import logging

from django.db import transaction

from notifications.services import notify_admins_new_comment

from .models import Comment

logger = logging.getLogger(__name__)


def add_comment(user, repair_request, content):
    owns_it = repair_request.user_id == user.pk
    if not (user.is_repair_staff or (user.is_customer and owns_it)):
        raise PermissionError("You can't comment on this repair request.")

    comment = Comment.objects.create(
        user=user, repair_request=repair_request, content=content
    )
    transaction.on_commit(lambda: _notify(comment))
    return comment


def _notify(comment):
    """The comment is already saved, so a mail or queue failure is only logged."""
    try:
        notify_admins_new_comment(comment)
    except Exception:
        logger.exception("Could not send notifications for comment %s", comment.pk)
