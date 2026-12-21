import pytest
from django.urls import reverse

from apps.core.exceptions import TenantAccessDeniedError
from apps.leads.models import Lead
from apps.organizations.models import Organization, OrganizationMembership
from apps.organizations.services import (
    MemberManagementError,
    add_or_invite_member,
    create_organization_with_owner,
    toggle_member_active,
    update_member_role,
)

from .factories import LeadFactory, UserFactory


@pytest.mark.django_db
def test_owner_can_add_employee_and_update_role():
    owner = UserFactory(email="owner@zeno.test")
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
def test_manager_cannot_assign_admin_or_owner_role():
    owner = UserFactory(email="owner2@zeno.test")
    manager = UserFactory(email="manager2@zeno.test")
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
def test_last_active_owner_cannot_be_demoted_or_deactivated():
    owner = UserFactory(email="solo@zeno.test")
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
def test_cross_tenant_member_update_denied():
    owner_a = UserFactory(email="a@zeno.test")
    owner_b = UserFactory(email="b@zeno.test")
    org_a, _ = create_organization_with_owner(name="Org A", owner=owner_a)
    _org_b, membership_b = create_organization_with_owner(name="Org B", owner=owner_b)

    with pytest.raises(TenantAccessDeniedError):
        update_member_role(
            organization=org_a,
            actor=owner_a,
            membership_id=membership_b.pk,
            new_role=OrganizationMembership.Role.MEMBER,
        )


@pytest.mark.django_db
def test_member_can_create_own_organization_via_view(client):
    owner = UserFactory(email="orgowner@zeno.test")
    member = UserFactory(email="orgmember@zeno.test")
    org, _ = create_organization_with_owner(name="Employer Org", owner=owner)
    OrganizationMembership.objects.create(
        organization=org,
        user=member,
        role=OrganizationMembership.Role.MEMBER,
        is_active=True,
    )

    client.force_login(member)
    empty_res = client.post(reverse("organizations:create"), data={"name": ""})
    assert empty_res.status_code == 302

    response = client.post(reverse("organizations:create"), data={"name": "Member Venture"})
    assert response.status_code == 302
    assert response.url == reverse("dashboard:home")

    new_org = Organization.objects.get(name="Member Venture")
    new_membership = OrganizationMembership.objects.get(organization=new_org, user=member)
    assert new_membership.role == OrganizationMembership.Role.OWNER
    assert client.session["active_organization_id"] == str(new_org.id)


@pytest.mark.django_db
def test_owner_can_convert_lead_via_view(client, org_a, owner_a):
    lead = LeadFactory(
        organization=org_a,
        status=Lead.Status.QUALIFIED,
        first_name="Ali",
        last_name="Rezaei",
        email="ali@lead.test",
        company_name="Lead Corp",
    )
    client.force_login(owner_a)
    response = client.post(reverse("leads:convert", args=[lead.id]))
    assert response.status_code == 302
    lead.refresh_from_db()
    assert lead.status == Lead.Status.CONVERTED
