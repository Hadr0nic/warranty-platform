from django.db import models
from django.conf import settings
from repairs.models import RepairRequest

User = settings.AUTH_USER_MODEL


class Comment(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='comments'
    )

    repair_request = models.ForeignKey(
        RepairRequest,
        on_delete=models.CASCADE,
        related_name='comments'
    )

    content = models.TextField()

    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Comment by user {self.user_id} on request {self.repair_request_id}"