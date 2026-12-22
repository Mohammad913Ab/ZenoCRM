from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.activities.models import Activity
from apps.activities.selectors import list_activities
from apps.core.exceptions import TenantAccessDeniedError
from apps.core.permissions import require_organization_role
from apps.customers.selectors import get_person_or_none, list_people
from apps.organizations.models import OrganizationMembership
from apps.organizations.selectors import list_organization_members
from apps.sales.selectors import get_deal_or_none, list_deals

from .models import Task
from .selectors import get_task_or_none, list_tasks
from .services import (
    InvalidTaskUpdateError,
    create_task,
    set_task_status,
    toggle_task_completion,
    update_task_assignment,
)


def _safe_next(request, fallback: str):
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect(fallback)


@login_required
@require_organization_role("member")
def task_list_view(request):
    status_filter = request.GET.get("status", "")
    priority_filter = request.GET.get("priority", "")
    assigned_to_filter = request.GET.get("assigned_to", "")
    assigned_role_filter = request.GET.get("assigned_role", "")
    person_filter = request.GET.get("person", "")
    deal_filter = request.GET.get("deal", "")
    search = request.GET.get("q", "")
    sort = request.GET.get("sort", "")

    tasks = list_tasks(
        organization=request.organization,
        status=status_filter,
        priority=priority_filter,
        assigned_to_id=assigned_to_filter,
        assigned_role=assigned_role_filter,
        person_id=person_filter,
        deal_id=deal_filter,
        search=search,
        sort=sort,
        current_user=request.user,
    )
    members = list_organization_members(organization=request.organization).filter(is_active=True)
    people = list_people(organization=request.organization)
    deals = list_deals(organization=request.organization)

    return render(
        request,
        "pages/tasks.html",
        {
            "tasks": tasks,
            "status_choices": Task.Status.choices,
            "priority_choices": Task.Priority.choices,
            "role_choices": OrganizationMembership.Role.choices,
            "members": members,
            "people": people,
            "deals": deals,
            "status_filter": status_filter,
            "priority_filter": priority_filter,
            "assigned_to_filter": assigned_to_filter,
            "assigned_role_filter": assigned_role_filter,
            "person_filter": person_filter,
            "deal_filter": deal_filter,
            "search": search,
            "sort": sort,
        },
    )


@login_required
@require_organization_role("member")
def task_detail_view(request, task_id):
    task = get_task_or_none(organization=request.organization, task_id=task_id)
    if task is None:
        raise Http404(_("Task not found."))

    members = list_organization_members(organization=request.organization).filter(is_active=True)
    activities = list_activities(organization=request.organization, task_id=str(task.id))
    return render(
        request,
        "pages/task_detail.html",
        {
            "task": task,
            "status_choices": Task.Status.choices,
            "role_choices": OrganizationMembership.Role.choices,
            "activity_type_choices": Activity.Type.choices,
            "members": members,
            "activities": activities,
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

    assigned_to = None
    assigned_to_id = request.POST.get("assigned_to", "").strip()
    if assigned_to_id:
        member = (
            list_organization_members(organization=request.organization)
            .filter(is_active=True, user_id=assigned_to_id)
            .first()
        )
        if member is not None:
            assigned_to = member.user

    assigned_role = request.POST.get("assigned_role", "").strip()
    person = None
    person_id = request.POST.get("person_id", "").strip()
    if person_id:
        person = get_person_or_none(organization=request.organization, person_id=person_id)

    deal = None
    deal_id = request.POST.get("deal_id", "").strip()
    if deal_id:
        deal = get_deal_or_none(organization=request.organization, deal_id=deal_id)

    try:
        create_task(
            organization=request.organization,
            title=title,
            description=request.POST.get("description", ""),
            due_date=request.POST.get("due_date") or None,
            priority=request.POST.get("priority", Task.Priority.MEDIUM),
            status=request.POST.get("status", Task.Status.OPEN),
            assigned_to=assigned_to,
            assigned_role=assigned_role,
            person=person,
            deal=deal,
        )
        messages.success(request, _("Task created."))
    except (InvalidTaskUpdateError, TenantAccessDeniedError) as exc:
        messages.error(request, str(exc))
    return _safe_next(request, "tasks:list")


@login_required
@require_organization_role("member")
@require_POST
def task_status_view(request, task_id):
    new_status = request.POST.get("status", "").strip()
    try:
        task = set_task_status(
            organization=request.organization,
            task_id=task_id,
            status=new_status,
        )
        messages.success(
            request,
            _("Task status updated to %(status)s.") % {"status": task.get_status_display()},
        )
    except (InvalidTaskUpdateError, TenantAccessDeniedError) as exc:
        messages.error(request, str(exc))
    return _safe_next(request, "tasks:list")


@login_required
@require_organization_role("member")
@require_POST
def task_assign_view(request, task_id):
    assigned_to = None
    assigned_to_id = request.POST.get("assigned_to", "").strip()
    if assigned_to_id:
        member = (
            list_organization_members(organization=request.organization)
            .filter(is_active=True, user_id=assigned_to_id)
            .first()
        )
        if member is not None:
            assigned_to = member.user
    assigned_role = request.POST.get("assigned_role", "").strip()

    try:
        update_task_assignment(
            organization=request.organization,
            task_id=task_id,
            assigned_to=assigned_to,
            assigned_role=assigned_role,
        )
        messages.success(request, _("Task assignment updated."))
    except (InvalidTaskUpdateError, TenantAccessDeniedError) as exc:
        messages.error(request, str(exc))
    return _safe_next(request, "tasks:list")


@login_required
@require_organization_role("member")
@require_POST
def task_toggle_view(request, task_id):
    try:
        toggle_task_completion(organization=request.organization, task_id=task_id)
    except TenantAccessDeniedError as exc:
        messages.error(request, str(exc))
    return _safe_next(request, "tasks:list")
