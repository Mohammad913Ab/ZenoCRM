from django.db.models import Q, QuerySet

from .models import Activity


def list_activities(
    *,
    organization,
    activity_type: str = "",
    person_id: str = "",
    company_id: str = "",
    lead_id: str = "",
    deal_id: str = "",
    task_id: str = "",
    search: str = "",
) -> QuerySet[Activity]:
    qs = Activity.objects.for_organization(organization).select_related(
        "actor", "person", "company", "lead", "deal", "task"
    )
    if activity_type:
        qs = qs.filter(activity_type=activity_type)
    if person_id:
        qs = qs.filter(person_id=person_id)
    if company_id:
        qs = qs.filter(company_id=company_id)
    if lead_id:
        qs = qs.filter(lead_id=lead_id)
    if deal_id:
        qs = qs.filter(deal_id=deal_id)
    if task_id:
        qs = qs.filter(task_id=task_id)
    if search:
        term = search.strip()
        qs = qs.filter(Q(subject__icontains=term) | Q(description__icontains=term))
    return qs


def get_activity_or_none(*, organization, activity_id) -> Activity | None:
    return (
        Activity.objects.for_organization(organization)
        .select_related("actor", "person", "company", "lead", "deal", "task")
        .filter(pk=activity_id)
        .first()
    )
