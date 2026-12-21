from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils.text import slugify
from django.utils.translation import gettext as _

from apps.core.exceptions import TenantAccessDeniedError, ZenoCRMError
from apps.core.permissions.roles import ROLE_RANK

from .models import Organization, OrganizationMembership

User = get_user_model()


class MemberManagementError(ZenoCRMError):
    """Raised when an employee membership change violates role or business rules."""


def _unique_slug(name: str) -> str:
    base = slugify(name) or "org"
    slug = base
    counter = 1
    while Organization.objects.filter(slug=slug).exists():
        counter += 1
        slug = f"{base}-{counter}"
    return slug


def _get_actor_membership(organization: Organization, actor) -> OrganizationMembership:
    membership = (
        OrganizationMembership.objects.filter(
            organization=organization,
            user=actor,
            is_active=True,
        ).first()
    )
    if membership is None:
        raise TenantAccessDeniedError(_("You do not belong to the requested organization."))
    return membership


def get_manageable_roles(actor_role: str) -> list[tuple[str, str]]:
    """
    Return the roles an actor can assign within their organization:
    - manager: member only
    - admin: member, manager, admin
    - owner: member, manager, admin, owner
    """
    if actor_role == OrganizationMembership.Role.OWNER:
        allowed = {
            OrganizationMembership.Role.MEMBER,
            OrganizationMembership.Role.MANAGER,
            OrganizationMembership.Role.ADMIN,
            OrganizationMembership.Role.OWNER,
        }
    elif actor_role == OrganizationMembership.Role.ADMIN:
        allowed = {
            OrganizationMembership.Role.MEMBER,
            OrganizationMembership.Role.MANAGER,
            OrganizationMembership.Role.ADMIN,
        }
    elif actor_role == OrganizationMembership.Role.MANAGER:
        allowed = {OrganizationMembership.Role.MEMBER}
    else:
        allowed = set()
    return [
        (value, label)
        for value, label in OrganizationMembership.Role.choices
        if value in allowed
    ]


def _ensure_can_manage_role(actor_role: str, target_role: str) -> None:
    allowed_values = {value for value, _label in get_manageable_roles(actor_role)}
    if target_role not in allowed_values:
        raise MemberManagementError(
            _("You do not have permission to assign or manage this role.")
        )


def _active_owner_count(organization: Organization, exclude_id=None) -> int:
    qs = OrganizationMembership.objects.select_for_update().filter(
        organization=organization,
        role=OrganizationMembership.Role.OWNER,
        is_active=True,
    )
    if exclude_id is not None:
        qs = qs.exclude(pk=exclude_id)
    return qs.count()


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
        raise TenantAccessDeniedError(_("You do not belong to the requested organization."))
    session["active_organization_id"] = str(membership.organization_id)
    return membership.organization


@transaction.atomic
def add_or_invite_member(
    *,
    organization: Organization,
    actor,
    email: str,
    role: str = OrganizationMembership.Role.MEMBER,
    first_name: str = "",
    last_name: str = "",
    password: str = "",
) -> tuple[OrganizationMembership, bool]:
    """
    Add a new or existing user to the active organization.
    Returns (membership, created_new_user).
    """
    normalized_email = (email or "").strip().lower()
    if not normalized_email:
        raise MemberManagementError(_("Email address is required."))

    valid_roles = {value for value, _label in OrganizationMembership.Role.choices}
    if role not in valid_roles:
        raise MemberManagementError(_("Invalid role selected."))

    actor_membership = _get_actor_membership(organization, actor)
    _ensure_can_manage_role(actor_membership.role, role)

    user = User.objects.filter(email__iexact=normalized_email).first()
    created_user = False
    if user is None:
        if password and len(password) < 8:
            raise MemberManagementError(
                _("Password must be at least 8 characters long.")
            )
        user = User.objects.create_user(
            email=normalized_email,
            password=password or None,
            first_name=first_name.strip(),
            last_name=last_name.strip(),
        )
        if not password:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        created_user = True

    existing = OrganizationMembership.objects.select_for_update().filter(
        organization=organization,
        user=user,
    ).first()
    if existing is not None:
        if existing.is_active:
            raise MemberManagementError(
                _("This user is already an active member of the organization.")
            )
        _ensure_can_manage_role(actor_membership.role, existing.role)
        existing.role = role
        existing.is_active = True
        existing.save(update_fields=["role", "is_active", "updated_at"])
        return existing, created_user

    membership = OrganizationMembership.objects.create(
        organization=organization,
        user=user,
        role=role,
        is_active=True,
    )
    return membership, created_user


@transaction.atomic
def update_member_role(
    *,
    organization: Organization,
    actor,
    membership_id,
    new_role: str,
) -> OrganizationMembership:
    """Update a member's role inside the organization with hierarchy & last-owner checks."""
    valid_roles = {value for value, _label in OrganizationMembership.Role.choices}
    if new_role not in valid_roles:
        raise MemberManagementError(_("Invalid role selected."))

    actor_membership = _get_actor_membership(organization, actor)
    target = (
        OrganizationMembership.objects.select_for_update()
        .select_related("user")
        .filter(organization=organization, pk=membership_id)
        .first()
    )
    if target is None:
        raise TenantAccessDeniedError(_("Member not found in the active organization."))

    if target.role == new_role:
        return target

    _ensure_can_manage_role(actor_membership.role, target.role)
    _ensure_can_manage_role(actor_membership.role, new_role)

    if (
        actor_membership.role != OrganizationMembership.Role.OWNER
        and ROLE_RANK.get(target.role, 0) >= ROLE_RANK.get(actor_membership.role, 0)
        and target.pk != actor_membership.pk
    ):
        raise MemberManagementError(
            _("You cannot change the role of a member at or above your level.")
        )

    if (
        target.role == OrganizationMembership.Role.OWNER
        and target.is_active
        and new_role != OrganizationMembership.Role.OWNER
        and _active_owner_count(organization, exclude_id=target.pk) == 0
    ):
        raise MemberManagementError(
            _("Cannot demote the last active owner of the organization.")
        )

    target.role = new_role
    target.save(update_fields=["role", "updated_at"])
    return target


@transaction.atomic
def toggle_member_active(
    *,
    organization: Organization,
    actor,
    membership_id,
) -> OrganizationMembership:
    """Activate or deactivate a member inside the active organization."""
    actor_membership = _get_actor_membership(organization, actor)
    target = (
        OrganizationMembership.objects.select_for_update()
        .select_related("user")
        .filter(organization=organization, pk=membership_id)
        .first()
    )
    if target is None:
        raise TenantAccessDeniedError(_("Member not found in the active organization."))

    _ensure_can_manage_role(actor_membership.role, target.role)

    if target.is_active and target.pk == actor_membership.pk:
        raise MemberManagementError(_("You cannot deactivate your own membership."))

    if (
        target.is_active
        and target.role == OrganizationMembership.Role.OWNER
        and _active_owner_count(organization, exclude_id=target.pk) == 0
    ):
        raise MemberManagementError(
            _("Cannot deactivate the last active owner of the organization.")
        )

    target.is_active = not target.is_active
    target.save(update_fields=["is_active", "updated_at"])
    return target
