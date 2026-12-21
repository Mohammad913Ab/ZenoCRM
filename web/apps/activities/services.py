from django.utils import timezone

from apps.core.exceptions import TenantAccessDeniedError

from .models import Activity


def log_activity(
    *,
    organization,
    activity_type: str,
    subject: str,
    description: str = "",
    occurred_at=None,
    actor=None,
    person=None,
    company=None,
    lead=None,
    deal=None,
) -> Activity:
    for related in (person, company, lead, deal):
        if related is not None and related.organization_id != organization.id:
            raise TenantAccessDeniedError(
                "Related record does not belong to the active organization."
            )

    return Activity.objects.create(
        organization=organization,
        activity_type=activity_type,
        subject=subject.strip(),
        description=description.strip(),
        occurred_at=occurred_at or timezone.now(),
        actor=actor,
        person=person,
        company=company,
        lead=lead,
        deal=deal,
    )
