from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.exceptions import TenantAccessDeniedError
from apps.core.permissions import has_min_role, require_organization_role
from apps.core.permissions.roles import ROLE_RANK

from .models import OrganizationMembership
from .selectors import list_organization_members, list_user_organizations
from .services import (
    MemberManagementError,
    add_or_invite_member,
    create_organization_with_owner,
    get_manageable_roles,
    switch_active_organization,
    toggle_member_active,
    update_member_role,
)


@login_required
def organization_list_view(request):
    organizations = list_user_organizations(user=request.user)
    members = (
        list_organization_members(organization=request.organization)
        if request.organization
        else []
    )
    membership = getattr(request, "organization_membership", None)
    can_manage_members = has_min_role(membership, "manager")
    manageable_roles = (
        get_manageable_roles(membership.role) if membership and can_manage_members else []
    )
    manageable_role_values = {value for value, _label in manageable_roles}
    active_owner_count = sum(
        1
        for m in members
        if m.role == OrganizationMembership.Role.OWNER and m.is_active
    )
    actor_rank = ROLE_RANK.get(membership.role, 0) if membership else 0
    member_rows = []
    for member in members:
        is_self = bool(membership and member.pk == membership.pk)
        is_last_owner = (
            member.role == OrganizationMembership.Role.OWNER
            and member.is_active
            and active_owner_count <= 1
        )
        can_manage_target = bool(
            can_manage_members
            and member.role in manageable_role_values
            and not is_last_owner
            and (
                membership.role == OrganizationMembership.Role.OWNER
                or ROLE_RANK.get(member.role, 0) < actor_rank
            )
        )
        member_rows.append(
            {
                "membership": member,
                "is_self": is_self,
                "is_last_owner": is_last_owner,
                "can_manage": can_manage_target,
                "can_toggle": can_manage_target and not is_self,
            }
        )
    return render(
        request,
        "pages/organizations.html",
        {
            "organizations": organizations,
            "members": members,
            "member_rows": member_rows,
            "can_manage_members": can_manage_members,
            "manageable_roles": manageable_roles,
            "role_choices": OrganizationMembership.Role.choices,
            "actor_role": membership.role if membership else "",
        },
    )


@login_required
@require_POST
def organization_create_view(request):
    name = request.POST.get("name", "").strip()
    if not name:
        messages.error(request, _("Organization name is required."))
        return redirect("organizations:list")
    org, _membership = create_organization_with_owner(name=name, owner=request.user)
    request.session["active_organization_id"] = str(org.id)
    messages.success(request, _("Workspace '%(name)s' created.") % {"name": org.name})
    return redirect("dashboard:home")


@login_required
@require_POST
def organization_switch_view(request):
    org_id = request.POST.get("organization_id", "").strip()
    try:
        org = switch_active_organization(
            session=request.session,
            user=request.user,
            organization_id=org_id,
        )
        messages.success(request, _("Switched to '%(name)s'.") % {"name": org.name})
    except TenantAccessDeniedError:
        messages.error(request, _("Access to the selected organization was denied."))
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect("dashboard:home")


@login_required
@require_organization_role("manager")
@require_POST
def member_add_view(request):
    email = request.POST.get("email", "").strip()
    role = request.POST.get("role", OrganizationMembership.Role.MEMBER).strip()
    first_name = request.POST.get("first_name", "").strip()
    last_name = request.POST.get("last_name", "").strip()
    password = request.POST.get("password", "")
    try:
        member, created_user = add_or_invite_member(
            organization=request.organization,
            actor=request.user,
            email=email,
            role=role,
            first_name=first_name,
            last_name=last_name,
            password=password,
        )
        if created_user:
            messages.success(
                request,
                _("Employee '%(email)s' created and added to the workspace.")
                % {"email": member.user.email},
            )
        else:
            messages.success(
                request,
                _("Existing user '%(email)s' added to the workspace.")
                % {"email": member.user.email},
            )
    except (MemberManagementError, TenantAccessDeniedError) as exc:
        messages.error(request, str(exc))
    return redirect("organizations:list")


@login_required
@require_organization_role("manager")
@require_POST
def member_role_update_view(request, membership_id):
    new_role = request.POST.get("role", "").strip()
    try:
        member = update_member_role(
            organization=request.organization,
            actor=request.user,
            membership_id=membership_id,
            new_role=new_role,
        )
        messages.success(
            request,
            _("Updated role for '%(email)s' to %(role)s.")
            % {"email": member.user.email, "role": member.get_role_display()},
        )
    except (MemberManagementError, TenantAccessDeniedError) as exc:
        messages.error(request, str(exc))
    return redirect("organizations:list")


@login_required
@require_organization_role("manager")
@require_POST
def member_toggle_view(request, membership_id):
    try:
        member = toggle_member_active(
            organization=request.organization,
            actor=request.user,
            membership_id=membership_id,
        )
        if member.is_active:
            messages.success(
                request,
                _("Member '%(email)s' reactivated.") % {"email": member.user.email},
            )
        else:
            messages.success(
                request,
                _("Member '%(email)s' deactivated.") % {"email": member.user.email},
            )
    except (MemberManagementError, TenantAccessDeniedError) as exc:
        messages.error(request, str(exc))
    return redirect("organizations:list")
