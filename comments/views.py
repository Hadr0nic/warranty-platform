from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from repairs.models import RepairRequest

from .services import add_comment

MAX_COMMENT_LENGTH = 2000


@login_required
@require_POST
def comment_create_view(request, repair_id):
    repair = get_object_or_404(
        RepairRequest.objects.visible_to(request.user), pk=repair_id
    )
    content = request.POST.get("content", "").strip()

    if not content:
        messages.error(request, "Write a comment before sending.")
    elif len(content) > MAX_COMMENT_LENGTH:
        messages.error(
            request, f"Keep comments under {MAX_COMMENT_LENGTH} characters."
        )
    else:
        add_comment(request.user, repair, content)
        messages.success(request, "Comment added.")
    return redirect("dashboard")
