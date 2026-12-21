from django.db import transaction
from django.utils.text import slugify

from apps.core.exceptions import TenantAccessDeniedError

from .models import Organization, OrganizationMembership


def _unique_slug(name: str) -> str:
    base = slugify(name) or "org"
    slug = base
    counter = 1
    while Organization.objects.filter(slug=slug).exists():
        counter += 1
        slug = f"{base}-{counter}"
    return slug


@transaction.atomic
def create_organization_with_owner(*, name: str, owner) -> tuple[Organization, OrganizationMembership]:
    """Controlled path to create a workspace and assign its initial Owner."""
    org = Organization.objects.create(name=name.strip(), slug=_unique_slug(name))
    membership = OrganizationMembership.objects.create(
        user=owner,
        organization=org,
        role=OrganizationMembership.Role.OWNER,
        is_active=True,
    )
    return org, membership


def switch_active_organization(*, session, user, organization_id: str) -> Organization:
    """Validate membership server-side before storing active organization in session."""
    membership = (
        OrganizationMembership.objects.select_related("organization")
        .filter(
            user=user,
            organization_id=organization_id,
            is_active=True,
            organization__is_active=True,
        )
        .first()
    )
    if membership is None:
        raise TenantAccessDeniedError("You do not belong to the requested organization.")
    session["active_organization_id"] = str(membership.organization_id)
    return membership.organization
