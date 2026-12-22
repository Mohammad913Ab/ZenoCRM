from django.db import transaction
from django.utils.translation import gettext as _

from apps.core.exceptions import TenantAccessDeniedError

from .models import Company, Person, PersonCompanyRelation


@transaction.atomic
def create_company(
    *,
    organization,
    name: str,
    legal_name: str = "",
    registration_number: str = "",
    industry: str = "",
    website: str = "",
    phone: str = "",
    email: str = "",
    city: str = "",
    notes: str = "",
    assigned_to=None,
) -> Company:
    return Company.objects.create(
        organization=organization,
        name=name.strip(),
        legal_name=legal_name.strip(),
        registration_number=registration_number.strip(),
        industry=industry.strip(),
        website=website.strip(),
        phone=phone.strip(),
        email=email.strip().lower(),
        city=city.strip(),
        notes=notes.strip(),
        assigned_to=assigned_to,
    )


@transaction.atomic
def create_person(
    *,
    organization,
    first_name: str,
    last_name: str = "",
    email: str = "",
    phone: str = "",
    job_title: str = "",
    notes: str = "",
    assigned_to=None,
    company: Company | None = None,
    role_title: str = "",
    is_primary: bool = False,
) -> Person:
    if company is not None and company.organization_id != organization.id:
        raise TenantAccessDeniedError(_("Company does not belong to the active organization."))

    person = Person.objects.create(
        organization=organization,
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        email=email.strip().lower(),
        phone=phone.strip(),
        job_title=job_title.strip(),
        notes=notes.strip(),
        assigned_to=assigned_to,
    )

    if company is not None:
        link_person_to_company(
            organization=organization,
            person=person,
            company=company,
            role_title=role_title or job_title,
            is_primary=is_primary,
        )

    return person


def link_person_to_company(
    *,
    organization,
    person: Person,
    company: Company,
    role_title: str = "",
    is_primary: bool = False,
) -> PersonCompanyRelation:
    if (
        person.organization_id != organization.id
        or company.organization_id != organization.id
    ):
        raise TenantAccessDeniedError(
            _("Both person and company must belong to the active organization.")
        )

    relation, _created = PersonCompanyRelation.objects.update_or_create(
        organization=organization,
        person=person,
        company=company,
        defaults={
            "role_title": role_title.strip(),
            "is_primary": is_primary,
        },
    )
    return relation
