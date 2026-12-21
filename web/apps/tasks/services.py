from django.utils import timezone

from apps.core.exceptions import TenantAccessDeniedError

from .models import Task


def create_task(
    *,
    organization,
    title: str,
    description: str = "",
    due_date=None,
    priority: str = Task.Priority.MEDIUM,
    assigned_to=None,
    person=None,
    deal=None,
) -> Task:
    for related in (person, deal):
        if related is not None and related.organization_id != organization.id:
            raise TenantAccessDeniedError(
                "Related record does not belong to the active organization."
            )

    return Task.objects.create(
        organization=organization,
        title=title.strip(),
        description=description.strip(),
        due_date=due_date,
        priority=priority,
        assigned_to=assigned_to,
        person=person,
        deal=deal,
    )


def toggle_task_completion(*, organization, task_id) -> Task:
    task = Task.objects.for_organization(organization).filter(pk=task_id).first()
    if task is None:
        raise TenantAccessDeniedError("Task not found in the active organization.")

    if task.status == Task.Status.COMPLETED:
        task.status = Task.Status.OPEN
        task.completed_at = None
    else:
        task.status = Task.Status.COMPLETED
        task.completed_at = timezone.now()

    task.save(update_fields=["status", "completed_at", "updated_at"])
    return task
