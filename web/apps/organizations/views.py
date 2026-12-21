from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.core.exceptions import TenantAccessDeniedError

from .selectors import list_organization_members, list_user_organizations
from .services import create_organization_with_owner, switch_active_organization


@login_required
def organization_list_view(request):
    organizations = list_user_organizations(user=request.user)
    members = (
        list_organization_members(organization=request.organization)
        if request.organization
        else []
    )
    return render(
        request,
        "pages/organizations.html",
        {"organizations": organizations, "members": members},
    )


@login_required
@require_POST
def organization_create_view(request):
    name = request.POST.get("name", "").strip()
    if not name:
        messages.error(request, "Organization name is required.")
        return redirect("organizations:list")
    org, _ = create_organization_with_owner(name=name, owner=request.user)
    request.session["active_organization_id"] = str(org.id)
    messages.success(request, f"Workspace '{org.name}' created.")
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
        messages.success(request, f"Switched to '{org.name}'.")
    except TenantAccessDeniedError:
        messages.error(request, "Access to the selected organization was denied.")
    return redirect(request.POST.get("next") or "dashboard:home")
