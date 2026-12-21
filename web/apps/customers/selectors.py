from django.db.models import Q, QuerySet

from .models import Company, Person


def list_people(*, organization, search: str = "") -> QuerySet[Person]:
    qs = (
        Person.objects.for_organization(organization)
        .select_related("assigned_to")
        .prefetch_related("companies")
    )
    if search:
        term = search.strip()
        qs = qs.filter(
            Q(first_name__icontains=term)
            | Q(last_name__icontains=term)
            | Q(email__icontains=term)
            | Q(job_title__icontains=term)
        )
    return qs


def list_companies(*, organization, search: str = "") -> QuerySet[Company]:
    qs = Company.objects.for_organization(organization).select_related("assigned_to")
    if search:
        term = search.strip()
        qs = qs.filter(
            Q(name__icontains=term)
            | Q(legal_name__icontains=term)
            | Q(industry__icontains=term)
            | Q(city__icontains=term)
        )
    return qs


def get_person_or_none(*, organization, person_id) -> Person | None:
    return (
        Person.objects.for_organization(organization)
        .select_related("assigned_to")
        .prefetch_related("company_relations__company")
        .filter(pk=person_id)
        .first()
    )


def get_company_or_none(*, organization, company_id) -> Company | None:
    return (
        Company.objects.for_organization(organization)
        .select_related("assigned_to")
        .prefetch_related("person_relations__person")
        .filter(pk=company_id)
        .first()
    )
