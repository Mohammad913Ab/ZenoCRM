from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core.exceptions import TenantAccessDeniedError, ZenoCRMError
from apps.organizations.models import OrganizationMembership

from .models import Task


class InvalidTaskUpdateError(ZenoCRMError):
    """Raised when a task status or assignment update is invalid."""


def _validate_assigned_role(assigned_role: str) -> str:
    role = (assigned_role or "").strip()
    if role and role not in OrganizationMembership.Role.values:
        raise InvalidTaskUpdateError(_("Invalid role group selected."))
    return role


def create_task(
    *,
    organization,
    title: str,
    description: str = "",
    due_date=None,
    priority: str = Task.Priority.MEDIUM,
    status: str = Task.Status.OPEN,
    assigned_to=None,
    assigned_role: str = "",
    person=None,
    deal=None,
) -> Task:
    for related in (person, deal):
        if related is not None and related.organization_id != organization.id:
            raise TenantAccessDeniedError(
                _("Related record does not belong to the active organization.")
            )
    if status not in Task.Status.values:
        status = Task.Status.OPEN
    if priority not in Task.Priority.values:
        priority = Task.Priority.MEDIUM
    validated_role = _validate_assigned_role(assigned_role)
    completed_at = timezone.now() if status == Task.Status.COMPLETED else None

    return Task.objects.create(
        organization=organization,
        title=title.strip(),
        description=description.strip(),
        due_date=due_date,
        priority=priority,
        status=status,
        completed_at=completed_at,
        assigned_to=assigned_to,
        assigned_role=validated_role,
        person=person,
        deal=deal,
    )


def set_task_status(*, organization, task_id, status: str) -> Task:
    if status not in Task.Status.values:
        raise InvalidTaskUpdateError(_("Invalid task status selected."))

    task = Task.objects.for_organization(organization).filter(pk=task_id).first()
    if task is None:
        raise TenantAccessDeniedError(_("Task not found in the active organization."))

    task.status = status
    task.completed_at = timezone.now() if status == Task.Status.COMPLETED else None
    task.save(update_fields=["status", "completed_at", "updated_at"])
    return task


def update_task_assignment(
    *,
    organization,
    task_id,
    assigned_to=None,
    assigned_role: str = "",
) -> Task:
    task = Task.objects.for_organization(organization).filter(pk=task_id).first()
    if task is None:
        raise TenantAccessDeniedError(_("Task not found in the active organization."))

    task.assigned_to = assigned_to
    task.assigned_role = _validate_assigned_role(assigned_role)
    task.save(update_fields=["assigned_to", "assigned_role", "updated_at"])
    return task


def toggle_task_completion(*, organization, task_id) -> Task:
    task = Task.objects.for_organization(organization).filter(pk=task_id).first()
    if task is None:
        raise TenantAccessDeniedError(_("Task not found in the active organization."))

    if task.status == Task.Status.COMPLETED:
        task.status = Task.Status.OPEN
        task.completed_at = None
    else:
        task.status = Task.Status.COMPLETED
        task.completed_at = timezone.now()

    task.save(update_fields=["status", "completed_at", "updated_at"])
    return task
