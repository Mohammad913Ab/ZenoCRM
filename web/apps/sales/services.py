from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core.exceptions import (
    InvalidDealTransitionError,
    TenantAccessDeniedError,
)
from apps.customers.models import Company, Person

from .models import Deal


@transaction.atomic
def create_deal(
    *,
    organization,
    title: str,
    amount: Decimal = Decimal("0"),
    stage: str = Deal.Stage.QUALIFICATION,
    expected_close_date=None,
    person: Person | None = None,
    company: Company | None = None,
    owner=None,
    notes: str = "",
) -> Deal:
    if person is not None and person.organization_id != organization.id:
        raise TenantAccessDeniedError(_("Person does not belong to the active organization."))
    if company is not None and company.organization_id != organization.id:
        raise TenantAccessDeniedError(_("Company does not belong to the active organization."))
    if amount < 0:
        raise InvalidDealTransitionError(_("Deal amount cannot be negative."))
    if stage not in Deal.Stage.values:
        stage = Deal.Stage.QUALIFICATION

    return Deal.objects.create(
        organization=organization,
        title=title.strip(),
        amount=amount,
        stage=stage,
        expected_close_date=expected_close_date,
        person=person,
        company=company,
        owner=owner,
        notes=notes.strip(),
    )


@transaction.atomic
def change_deal_stage(
    *,
    organization,
    deal_id,
    new_stage: str,
    actor,
    lost_reason: str = "",
) -> Deal:
    if new_stage not in Deal.Stage.values:
        raise InvalidDealTransitionError(
            _("Unsupported deal stage: %(stage)s") % {"stage": new_stage}
        )

    deal = Deal.objects.select_for_update().for_organization(organization).filter(pk=deal_id).first()
    if deal is None:
        raise TenantAccessDeniedError(_("Deal not found in the active organization."))

    if new_stage == Deal.Stage.LOST and not lost_reason.strip():
        raise InvalidDealTransitionError(
            _("A lost reason is required when marking a deal as Lost.")
        )

    deal.stage = new_stage
    if new_stage in Deal.CLOSED_STAGES:
        deal.closed_at = timezone.now()
        deal.closed_by = actor
        deal.lost_reason = lost_reason.strip() if new_stage == Deal.Stage.LOST else ""
    else:
        deal.closed_at = None
        deal.closed_by = None
        deal.lost_reason = ""

    deal.save(
        update_fields=["stage", "closed_at", "closed_by", "lost_reason", "updated_at"]
    )
    return deal
