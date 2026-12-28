from comments.models import Comment
from repairs.models import RepairRequest

from notifications.services import notify_admins_new_comment


def add_comment(user, repair_request, content):
    if user.role == "customer" and repair_request.user != user:
        raise PermissionError("Customers can only comment on their own repair requests.")

    if user.role == "admin0":
        raise PermissionError("Messenger admin cannot comment.")

    comment = Comment.objects.create(
        user=user,
        repair_request=repair_request,
        content=content
    )
    notify_admins_new_comment(comment)

    return comment

