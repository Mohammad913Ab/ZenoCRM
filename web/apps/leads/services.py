from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core.exceptions import (
    InvalidLeadConversionError,
    TenantAccessDeniedError,
)
from apps.customers.models import Company, Person
from apps.customers.services import (
    create_company,
    create_person,
    link_person_to_company,
)

from .models import Lead


@transaction.atomic
def create_lead(
    *,
    organization,
    title: str,
    first_name: str = "",
    last_name: str = "",
    email: str = "",
    phone: str = "",
    company_name: str = "",
    job_title: str = "",
    source: str = Lead.Source.MANUAL,
    notes: str = "",
    assigned_to=None,
) -> Lead:
    if source not in Lead.Source.values:
        source = Lead.Source.MANUAL
    return Lead.objects.create(
        organization=organization,
        title=title.strip(),
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        email=email.strip().lower(),
        phone=phone.strip(),
        company_name=company_name.strip(),
        job_title=job_title.strip(),
        source=source,
        status=Lead.Status.NEW,
        notes=notes.strip(),
        assigned_to=assigned_to,
    )


@transaction.atomic
def update_lead_status(*, organization, lead_id, status: str) -> Lead:
    """Update a non-converted lead's workflow status inside the active organization."""
    allowed_statuses = {
        Lead.Status.NEW,
        Lead.Status.CONTACTED,
        Lead.Status.QUALIFIED,
        Lead.Status.DISQUALIFIED,
    }
    if status not in allowed_statuses:
        raise InvalidLeadConversionError(_("Invalid lead status selected."))

    lead = (
        Lead.objects.select_for_update()
        .for_organization(organization)
        .filter(pk=lead_id)
        .first()
    )
    if lead is None:
        raise TenantAccessDeniedError(_("Lead not found in the active organization."))
    if lead.status == Lead.Status.CONVERTED:
        raise InvalidLeadConversionError(_("Converted leads cannot change status."))

    lead.status = status
    lead.save(update_fields=["status", "updated_at"])
    return lead


@transaction.atomic
def convert_lead_to_customer(
    *,
    organization,
    lead_id,
    actor,
    existing_person_id=None,
    existing_company_id=None,
) -> tuple[Lead, Person | None, Company | None]:
    """
    Atomically convert a Qualified lead into Person and/or Company records.
    Uses select_for_update() to prevent duplicate or concurrent conversion.
    """
    lead = (
        Lead.objects.select_for_update()
        .for_organization(organization)
        .filter(pk=lead_id)
        .first()
    )
    if lead is None:
        raise TenantAccessDeniedError(_("Lead not found in the active organization."))

    if lead.status == Lead.Status.CONVERTED:
        raise InvalidLeadConversionError(_("Lead has already been converted."))

    if lead.status != Lead.Status.QUALIFIED:
        raise InvalidLeadConversionError(
            _("Only qualified leads can be converted to customers.")
        )

    company: Company | None = None
    if existing_company_id:
        company = Company.objects.for_organization(organization).filter(
            pk=existing_company_id
        ).first()
        if company is None:
            raise TenantAccessDeniedError(
                _("Selected company does not belong to the active organization.")
            )
    elif lead.company_id:
        company = lead.company
    elif lead.company_name:
        company = Company.objects.for_organization(organization).filter(
            name__iexact=lead.company_name
        ).first()
        if company is None:
            company = create_company(
                organization=organization,
                name=lead.company_name,
                email=lead.email if not lead.first_name else "",
                phone=lead.phone if not lead.first_name else "",
                notes=lead.notes,
                assigned_to=lead.assigned_to or actor,
            )

    person: Person | None = None
    if existing_person_id:
        person = Person.objects.for_organization(organization).filter(
            pk=existing_person_id
        ).first()
        if person is None:
            raise TenantAccessDeniedError(
                _("Selected person does not belong to the active organization.")
            )
    elif lead.person_id:
        person = lead.person
    elif lead.first_name or lead.email:
        if lead.email:
            person = Person.objects.for_organization(organization).filter(
                email__iexact=lead.email
            ).first()
        if person is None:
            person = create_person(
                organization=organization,
                first_name=lead.first_name or lead.title,
                last_name=lead.last_name,
                email=lead.email,
                phone=lead.phone,
                job_title=lead.job_title,
                notes=lead.notes,
                assigned_to=lead.assigned_to or actor,
            )

    if person is None and company is None:
        raise InvalidLeadConversionError(
            _("Lead must include person or company details before conversion.")
        )

    if person is not None and company is not None:
        link_person_to_company(
            organization=organization,
            person=person,
            company=company,
            role_title=lead.job_title,
            is_primary=True,
        )

    lead.status = Lead.Status.CONVERTED
    lead.converted_at = timezone.now()
    lead.converted_by = actor
    lead.converted_person = person
    lead.converted_company = company
    lead.save(
        update_fields=[
            "status",
            "converted_at",
            "converted_by",
            "converted_person",
            "converted_company",
            "updated_at",
        ]
    )
    return lead, person, company
