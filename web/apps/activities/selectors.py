from django.db.models import QuerySet

from .models import Activity


def list_activities(*, organization, activity_type: str = "") -> QuerySet[Activity]:
    qs = Activity.objects.for_organization(organization).select_related(
        "actor", "person", "company", "lead", "deal"
    )
    if activity_type:
        qs = qs.filter(activity_type=activity_type)
    return qs
