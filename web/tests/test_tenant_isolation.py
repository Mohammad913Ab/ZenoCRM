import pytest
from django.urls import reverse

from apps.core.exceptions import TenantAccessDeniedError
from apps.customers.selectors import list_companies, list_people
from apps.customers.services import link_person_to_company
from apps.organizations.services import switch_active_organization

from .factories import CompanyFactory, PersonFactory


@pytest.mark.django_db
def test_customer_queries_are_isolated_by_organization(org_a, org_b):
    person_a = PersonFactory(organization=org_a, email="a@alpha.example")
    person_b = PersonFactory(organization=org_b, email="b@beta.example")
    company_a = CompanyFactory(organization=org_a, name="Alpha Systems")
    company_b = CompanyFactory(organization=org_b, name="Beta Systems")

    assert list(list_people(organization=org_a)) == [person_a]
    assert list(list_people(organization=org_b)) == [person_b]
    assert list(list_companies(organization=org_a)) == [company_a]
    assert list(list_companies(organization=org_b)) == [company_b]


@pytest.mark.django_db
def test_cross_tenant_person_company_link_is_rejected(org_a, org_b):
    person_a = PersonFactory(organization=org_a)
    company_b = CompanyFactory(organization=org_b)

    with pytest.raises(TenantAccessDeniedError):
        link_person_to_company(
            organization=org_a,
            person=person_a,
            company=company_b,
        )


@pytest.mark.django_db
def test_switch_organization_rejects_non_member(owner_a, org_b):
    with pytest.raises(TenantAccessDeniedError):
        switch_active_organization(
            session={},
            user=owner_a,
            organization_id=str(org_b.id),
        )


@pytest.mark.django_db
def test_detail_view_returns_404_for_other_tenant_record(client, owner_a, org_b):
    person_b = PersonFactory(organization=org_b)
    client.force_login(owner_a)
    url = reverse("customers:person_detail", args=[person_b.id])
    response = client.get(url)
    assert response.status_code == 404
