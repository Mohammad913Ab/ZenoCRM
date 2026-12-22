from django.db.models import Case, Count, IntegerField, Q, QuerySet, Value, When
from django.utils import timezone

from .models import Task


def list_tasks(
    *,
    organization,
    status: str = "",
    priority: str = "",
    assigned_to_id: str = "",
    assigned_role: str = "",
    person_id: str = "",
    deal_id: str = "",
    search: str = "",
    sort: str = "",
    current_user=None,
) -> QuerySet[Task]:
    qs = (
        Task.objects.for_organization(organization)
        .select_related("assigned_to", "person", "deal")
        .annotate(activity_count=Count("activities"))
    )

    if status == "overdue":
        qs = qs.exclude(status=Task.Status.COMPLETED).filter(due_date__lt=timezone.localdate())
    elif status:
        qs = qs.filter(status=status)

    if priority:
        qs = qs.filter(priority=priority)

    if assigned_to_id == "me" and current_user is not None:
        qs = qs.filter(
            Q(assigned_to=current_user)
            | Q(assigned_to__isnull=True, assigned_role__in=_user_roles(organization, current_user))
        )
    elif assigned_to_id == "unassigned":
        qs = qs.filter(assigned_to__isnull=True, assigned_role="")
    elif assigned_to_id:
        qs = qs.filter(assigned_to_id=assigned_to_id)

    if assigned_role:
        qs = qs.filter(assigned_role=assigned_role)

    if person_id:
        qs = qs.filter(person_id=person_id)

    if deal_id:
        qs = qs.filter(deal_id=deal_id)

    if search:
        term = search.strip()
        qs = qs.filter(Q(title__icontains=term) | Q(description__icontains=term))

    if sort == "due_date":
        qs = qs.order_by("due_date", "-created_at")
    elif sort == "priority":
        qs = qs.annotate(
            priority_rank=Case(
                When(priority=Task.Priority.HIGH, then=Value(1)),
                When(priority=Task.Priority.MEDIUM, then=Value(2)),
                When(priority=Task.Priority.LOW, then=Value(3)),
                default=Value(4),
                output_field=IntegerField(),
            )
        ).order_by("priority_rank", "due_date", "-created_at")
    elif sort == "newest":
        qs = qs.order_by("-created_at")
    else:
        qs = qs.order_by("status", "due_date", "-created_at")

    return qs


def _user_roles(organization, user) -> list[str]:
    from apps.organizations.models import OrganizationMembership

    return list(
        OrganizationMembership.objects.filter(
            organization=organization, user=user, is_active=True
        ).values_list("role", flat=True)
    )


def get_task_or_none(*, organization, task_id) -> Task | None:
    return (
        Task.objects.for_organization(organization)
        .select_related("assigned_to", "person", "deal")
        .filter(pk=task_id)
        .first()
    )


def overdue_tasks(*, organization) -> QuerySet[Task]:
    return (
        Task.objects.for_organization(organization)
        .exclude(status=Task.Status.COMPLETED)
        .filter(due_date__lt=timezone.localdate())
    )
