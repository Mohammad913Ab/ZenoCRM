from django.utils import timezone
from django.utils.translation import gettext as _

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
    task=None,
) -> Activity:
    for related in (person, company, lead, deal, task):
        if related is not None and related.organization_id != organization.id:
            raise TenantAccessDeniedError(
                _("Related record does not belong to the active organization.")
            )

    if activity_type not in Activity.Type.values:
        activity_type = Activity.Type.NOTE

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
        task=task,
    )
