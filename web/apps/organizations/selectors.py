from django.db.models import QuerySet

from .models import Organization, OrganizationMembership


def list_user_organizations(*, user) -> QuerySet[Organization]:
    return Organization.objects.filter(
        is_active=True,
        memberships__user=user,
        memberships__is_active=True,
    ).order_by("name")


def list_organization_members(*, organization: Organization) -> QuerySet[OrganizationMembership]:
    return (
        OrganizationMembership.objects.select_related("user")
        .filter(organization=organization)
        .order_by("role", "user__email")
    )


def get_organization_by_token(*, token: str) -> Organization | None:
    if not token:
        return None
    return Organization.objects.filter(lead_capture_token=token, is_active=True).first()
