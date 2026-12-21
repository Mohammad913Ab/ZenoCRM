import pytest

from apps.core.exceptions import (
    InvalidLeadConversionError,
    TenantAccessDeniedError,
)
from apps.leads.models import Lead
from apps.leads.services import convert_lead_to_customer

from .factories import LeadFactory


@pytest.mark.django_db
def test_qualified_lead_converts_atomically_to_person_and_company(org_a, owner_a):
    lead = LeadFactory(
        organization=org_a,
        status=Lead.Status.QUALIFIED,
        first_name="Sara",
        last_name="Kiani",
        email="sara@prospect.example",
        company_name="Prospect Labs",
        job_title="Director",
    )

    updated, person, company = convert_lead_to_customer(
        organization=org_a,
        lead_id=lead.id,
        actor=owner_a,
    )

    assert updated.status == Lead.Status.CONVERTED
    assert updated.converted_by == owner_a
    assert updated.converted_at is not None
    assert person is not None and person.organization == org_a
    assert company is not None and company.organization == org_a
    assert person.companies.filter(pk=company.pk).exists()


@pytest.mark.django_db
def test_duplicate_lead_conversion_is_blocked(org_a, owner_a):
    lead = LeadFactory(organization=org_a, status=Lead.Status.QUALIFIED)
    convert_lead_to_customer(organization=org_a, lead_id=lead.id, actor=owner_a)

    with pytest.raises(InvalidLeadConversionError):
        convert_lead_to_customer(organization=org_a, lead_id=lead.id, actor=owner_a)


@pytest.mark.django_db
def test_unqualified_lead_cannot_be_converted(org_a, owner_a):
    lead = LeadFactory(organization=org_a, status=Lead.Status.NEW)

    with pytest.raises(InvalidLeadConversionError):
        convert_lead_to_customer(organization=org_a, lead_id=lead.id, actor=owner_a)


@pytest.mark.django_db
def test_cross_tenant_lead_conversion_is_denied(org_a, org_b, owner_a):
    lead_b = LeadFactory(organization=org_b, status=Lead.Status.QUALIFIED)

    with pytest.raises(TenantAccessDeniedError):
        convert_lead_to_customer(organization=org_a, lead_id=lead_b.id, actor=owner_a)
