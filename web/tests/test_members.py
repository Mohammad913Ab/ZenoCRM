import pytest

from apps.core.exceptions import TenantAccessDeniedError
from apps.organizations.models import OrganizationMembership
from apps.organizations.services import (
    MemberManagementError,
    add_or_invite_member,
    create_organization_with_owner,
    toggle_member_active,
    update_member_role,
)


@pytest.mark.django_db
def test_owner_can_add_employee_and_update_role(user_factory):
    owner = user_factory(email="owner@zeno.test")
    org, _ = create_organization_with_owner(name="Zeno Team", owner=owner)

    membership, created_user = add_or_invite_member(
        organization=org,
        actor=owner,
        email="staff@zeno.test",
        first_name="Sara",
        last_name="Amini",
        role=OrganizationMembership.Role.MEMBER,
        password="StrongPassword123",
    )
    assert created_user is True
    assert membership.role == OrganizationMembership.Role.MEMBER
    assert membership.is_active is True

    updated = update_member_role(
        organization=org,
        actor=owner,
        membership_id=membership.pk,
        new_role=OrganizationMembership.Role.MANAGER,
    )
    assert updated.role == OrganizationMembership.Role.MANAGER


@pytest.mark.django_db
def test_manager_cannot_assign_admin_or_owner_role(user_factory):
    owner = user_factory(email="owner2@zeno.test")
    manager = user_factory(email="manager2@zeno.test")
    org, _ = create_organization_with_owner(name="Scoped Org", owner=owner)
    OrganizationMembership.objects.create(
        organization=org,
        user=manager,
        role=OrganizationMembership.Role.MANAGER,
        is_active=True,
    )

    with pytest.raises(MemberManagementError):
        add_or_invite_member(
            organization=org,
            actor=manager,
            email="newadmin@zeno.test",
            role=OrganizationMembership.Role.ADMIN,
        )

    member, _ = add_or_invite_member(
        organization=org,
        actor=manager,
        email="rep@zeno.test",
        role=OrganizationMembership.Role.MEMBER,
    )
    assert member.role == OrganizationMembership.Role.MEMBER


@pytest.mark.django_db
def test_last_active_owner_cannot_be_demoted_or_deactivated(user_factory):
    owner = user_factory(email="solo@zeno.test")
    org, owner_membership = create_organization_with_owner(name="Solo Org", owner=owner)

    with pytest.raises(MemberManagementError):
        update_member_role(
            organization=org,
            actor=owner,
            membership_id=owner_membership.pk,
            new_role=OrganizationMembership.Role.ADMIN,
        )

    with pytest.raises(MemberManagementError):
        toggle_member_active(
            organization=org,
            actor=owner,
            membership_id=owner_membership.pk,
        )


@pytest.mark.django_db
def test_cross_tenant_member_update_denied(user_factory):
    owner_a = user_factory(email="a@zeno.test")
    owner_b = user_factory(email="b@zeno.test")
    org_a, _ = create_organization_with_owner(name="Org A", owner=owner_a)
    org_b, membership_b = create_organization_with_owner(name="Org B", owner=owner_b)

    with pytest.raises(TenantAccessDeniedError):
        update_member_role(
            organization=org_a,
            actor=owner_a,
            membership_id=membership_b.pk,
            new_role=OrganizationMembership.Role.MEMBER,
        )
