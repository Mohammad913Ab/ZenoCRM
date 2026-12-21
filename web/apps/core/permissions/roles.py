from functools import wraps

from django.core.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

ROLE_RANK = {
    "member": 10,
    "manager": 20,
    "admin": 30,
    "owner": 40,
}


def get_membership_for_user(user, organization):
    if not user or not user.is_authenticated or organization is None:
        return None
    from apps.organizations.models import OrganizationMembership

    return (
        OrganizationMembership.objects.select_related("organization")
        .filter(user=user, organization=organization, is_active=True)
        .first()
    )


def has_min_role(membership, min_role: str) -> bool:
    if membership is None or not membership.is_active:
        return False
    return ROLE_RANK.get(membership.role, 0) >= ROLE_RANK.get(min_role, 999)


def require_organization_role(min_role: str = "member"):
    """Decorator enforcing authenticated membership and minimum role inside the active org."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                raise PermissionDenied("Authentication required.")
            membership = getattr(request, "organization_membership", None)
            if not has_min_role(membership, min_role):
                raise PermissionDenied("Insufficient permissions in this organization.")
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator


class HasOrganizationRole(BasePermission):
    """DRF permission checking active organization membership and minimum role."""

    min_role = "member"

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        min_role = getattr(view, "required_org_role", self.min_role)
        membership = getattr(request, "organization_membership", None)
        return has_min_role(membership, min_role)
