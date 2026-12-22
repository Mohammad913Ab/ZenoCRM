from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.activities.models import Activity
from apps.activities.selectors import list_activities
from apps.core.exceptions import InvalidLeadConversionError, TenantAccessDeniedError
from apps.core.permissions import has_min_role, require_organization_role

from .models import Lead
from .selectors import get_lead_or_none, list_leads
from .services import convert_lead_to_customer, create_lead, update_lead_status


def _safe_next(request, fallback: str):
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect(fallback)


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
    editable_status_choices = [
        (value, label)
        for value, label in Lead.Status.choices
        if value != Lead.Status.CONVERTED
    ]
    membership = getattr(request, "organization_membership", None)
    return render(
        request,
        "pages/leads.html",
        {
            "leads": leads,
            "status_choices": Lead.Status.choices,
            "editable_status_choices": editable_status_choices,
            "source_choices": Lead.Source.choices,
            "status_filter": status_filter,
            "search": search,
            "can_convert": has_min_role(membership, "manager"),
        },
    )


@login_required
@require_organization_role("member")
def lead_detail_view(request, lead_id):
    lead = get_lead_or_none(organization=request.organization, lead_id=lead_id)
    if lead is None:
        raise Http404(_("Lead not found."))
    editable_status_choices = [
        (value, label)
        for value, label in Lead.Status.choices
        if value != Lead.Status.CONVERTED
    ]
    membership = getattr(request, "organization_membership", None)
    activities = list_activities(organization=request.organization, lead_id=str(lead.id))
    return render(
        request,
        "pages/lead_detail.html",
        {
            "lead": lead,
            "editable_status_choices": editable_status_choices,
            "activity_type_choices": Activity.Type.choices,
            "activities": activities,
            "can_convert": has_min_role(membership, "manager"),
        },
    )


@login_required
@require_organization_role("member")
@require_POST
def lead_create_view(request):
    title = request.POST.get("title", "").strip()
    if not title:
        messages.error(request, _("Lead title is required."))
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
    messages.success(request, _("Lead created."))
    return redirect("leads:list")


@login_required
@require_organization_role("member")
@require_POST
def lead_status_view(request, lead_id):
    new_status = request.POST.get("status", "").strip()
    try:
        lead = update_lead_status(
            organization=request.organization,
            lead_id=lead_id,
            status=new_status,
        )
        messages.success(
            request,
            _("Lead status updated to %(status)s.")
            % {"status": lead.get_status_display()},
        )
    except (InvalidLeadConversionError, TenantAccessDeniedError) as exc:
        messages.error(request, str(exc))
    return _safe_next(request, "leads:list")


@login_required
@require_organization_role("manager")
@require_POST
def lead_convert_view(request, lead_id):
    try:
        _lead, person, company = convert_lead_to_customer(
            organization=request.organization,
            lead_id=lead_id,
            actor=request.user,
            existing_person_id=request.POST.get("person_id") or None,
            existing_company_id=request.POST.get("company_id") or None,
        )
        parts = [label for label, obj in [(_("person"), person), (_("company"), company)] if obj]
        messages.success(
            request,
            _("Lead converted (%(parts)s).") % {"parts": ", ".join(parts)},
        )
    except (InvalidLeadConversionError, TenantAccessDeniedError) as exc:
        messages.error(request, str(exc))
    return _safe_next(request, "leads:list")
