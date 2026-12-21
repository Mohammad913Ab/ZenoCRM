import pytest
from django.urls import reverse

from apps.leads.models import Lead


@pytest.mark.django_db
def test_lead_capture_api_requires_valid_token(client):
    url = reverse("leads_api:capture")
    response = client.post(url, data={"title": "Inbound"}, content_type="application/json")
    assert response.status_code == 401


@pytest.mark.django_db
def test_lead_capture_api_creates_lead_scoped_to_org(client, org_a, org_b):
    url = reverse("leads_api:capture")
    response = client.post(
        url,
        data={
            "title": "Website Demo Request",
            "first_name": "Nadia",
            "email": "nadia@site.example",
            "company_name": "Site Co",
        },
        content_type="application/json",
        HTTP_X_ORGANIZATION_TOKEN=org_a.lead_capture_token,
    )
    assert response.status_code == 201
    assert Lead.objects.for_organization(org_a).count() == 1
    assert Lead.objects.for_organization(org_b).count() == 0
    lead = Lead.objects.for_organization(org_a).first()
    assert lead.source == Lead.Source.API
