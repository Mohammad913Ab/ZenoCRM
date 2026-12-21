from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.core.exceptions import InvalidLeadConversionError, TenantAccessDeniedError
from apps.core.permissions import require_organization_role

from .models import Lead
from .selectors import list_leads
from .services import convert_lead_to_customer, create_lead


@login_required
@require_organization_role("member")
def lead_list_view(request):
    status_filter = request.GET.get("status", "")
    search = request.GET.get("q", "")
    leads = list_leads(
        organization=request.organization,
        status=status_filter,
        search=search,
    )
    return render(
        request,
        "pages/leads.html",
        {
            "leads": leads,
            "status_choices": Lead.Status.choices,
            "status_filter": status_filter,
            "search": search,
        },
    )


@login_required
@require_organization_role("member")
@require_POST
def lead_create_view(request):
    title = request.POST.get("title", "").strip()
    if not title:
        messages.error(request, "Lead title is required.")
        return redirect("leads:list")

    create_lead(
        organization=request.organization,
        title=title,
        first_name=request.POST.get("first_name", ""),
        last_name=request.POST.get("last_name", ""),
        email=request.POST.get("email", ""),
        phone=request.POST.get("phone", ""),
        company_name=request.POST.get("company_name", ""),
        job_title=request.POST.get("job_title", ""),
        source=request.POST.get("source", Lead.Source.MANUAL),
        notes=request.POST.get("notes", ""),
        assigned_to=request.user,
    )
    messages.success(request, "Lead created.")
    return redirect("leads:list")


@login_required
@require_organization_role("manager")
@require_POST
def lead_convert_view(request, lead_id):
    try:
        _, person, company = convert_lead_to_customer(
            organization=request.organization,
            lead_id=lead_id,
            actor=request.user,
            existing_person_id=request.POST.get("person_id") or None,
            existing_company_id=request.POST.get("company_id") or None,
        )
        parts = [label for label, obj in [("person", person), ("company", company)] if obj]
        messages.success(request, f"Lead converted ({', '.join(parts)}).")
    except (InvalidLeadConversionError, TenantAccessDeniedError) as exc:
        messages.error(request, str(exc))
    return redirect("leads:list")
