from django.db.models import QuerySet
from django.utils import timezone

from .models import Task


def list_tasks(*, organization, status: str = "") -> QuerySet[Task]:
    qs = Task.objects.for_organization(organization).select_related(
        "assigned_to", "person", "deal"
    )
    if status:
        qs = qs.filter(status=status)
    return qs


def overdue_tasks(*, organization) -> QuerySet[Task]:
    return (
        Task.objects.for_organization(organization)
        .exclude(status=Task.Status.COMPLETED)
        .filter(due_date__lt=timezone.localdate())
    )
