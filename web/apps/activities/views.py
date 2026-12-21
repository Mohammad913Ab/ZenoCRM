from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.permissions import require_organization_role

from .models import Activity
from .selectors import list_activities
from .services import log_activity


@login_required
@require_organization_role("member")
def activity_list_view(request):
    activity_type = request.GET.get("type", "")
    activities = list_activities(
        organization=request.organization,
        activity_type=activity_type,
    )
    return render(
        request,
        "pages/activities.html",
        {
            "activities": activities,
            "type_choices": Activity.Type.choices,
            "activity_type": activity_type,
        },
    )


@login_required
@require_organization_role("member")
@require_POST
def activity_create_view(request):
    subject = request.POST.get("subject", "").strip()
    if not subject:
        messages.error(request, _("Subject is required."))
        return redirect("activities:list")

    log_activity(
        organization=request.organization,
        activity_type=request.POST.get("activity_type", Activity.Type.NOTE),
        subject=subject,
        description=request.POST.get("description", ""),
        actor=request.user,
    )
    messages.success(request, _("Activity recorded."))
    return redirect("activities:list")
