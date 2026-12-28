from django.shortcuts import render, get_object_or_404, redirect
from .services import add_comment
from repairs.models import RepairRequest

def comment_create_view(request, repair_id):
    repair = get_object_or_404(RepairRequest, id=repair_id)

    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        if not content:
            #return redirect("repair_detail", repair_id=repair_id)
            return redirect("dashboard")


        try:
            add_comment(request.user, repair, content)
        except PermissionError:
            #return redirect("repair_detail", repair_id=repair_id)
            return redirect("dashboard")


        #return redirect("repair_detail", repair_id=repair_id)
        return redirect("dashboard")


