from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.exceptions import TenantAccessDeniedError
from apps.core.permissions import require_organization_role

from .models import Task
from .selectors import list_tasks
from .services import create_task, toggle_task_completion


@login_required
@require_organization_role("member")
def task_list_view(request):
    status_filter = request.GET.get("status", "")
    tasks = list_tasks(organization=request.organization, status=status_filter)
    return render(
        request,
        "pages/tasks.html",
        {
            "tasks": tasks,
            "status_choices": Task.Status.choices,
            "priority_choices": Task.Priority.choices,
            "status_filter": status_filter,
        },
    )


@login_required
@require_organization_role("member")
@require_POST
def task_create_view(request):
    title = request.POST.get("title", "").strip()
    if not title:
        messages.error(request, _("Task title is required."))
        return redirect("tasks:list")

    create_task(
        organization=request.organization,
        title=title,
        description=request.POST.get("description", ""),
        due_date=request.POST.get("due_date") or None,
        priority=request.POST.get("priority", Task.Priority.MEDIUM),
        assigned_to=request.user,
    )
    messages.success(request, _("Task created."))
    return redirect("tasks:list")


@login_required
@require_organization_role("member")
@require_POST
def task_toggle_view(request, task_id):
    try:
        toggle_task_completion(organization=request.organization, task_id=task_id)
    except TenantAccessDeniedError as exc:
        messages.error(request, str(exc))
    return redirect("tasks:list")
