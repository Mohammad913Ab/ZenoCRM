from django.db.models import Q, QuerySet

from .models import Lead


def list_leads(*, organization, status: str = "", search: str = "") -> QuerySet[Lead]:
    qs = Lead.objects.for_organization(organization).select_related(
        "assigned_to", "person", "company", "converted_person", "converted_company"
    )
    if status:
        qs = qs.filter(status=status)
    if search:
        term = search.strip()
        qs = qs.filter(
            Q(title__icontains=term)
            | Q(first_name__icontains=term)
            | Q(last_name__icontains=term)
            | Q(company_name__icontains=term)
            | Q(email__icontains=term)
        )
    return qs


def get_lead_or_none(*, organization, lead_id) -> Lead | None:
    return (
        Lead.objects.for_organization(organization)
        .select_related("assigned_to", "person", "company")
        .filter(pk=lead_id)
        .first()
    )
