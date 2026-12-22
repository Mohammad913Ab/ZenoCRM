from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.exceptions import TenantAccessDeniedError
from apps.core.permissions import require_organization_role
from apps.customers.selectors import (
    get_company_or_none,
    get_person_or_none,
    list_companies,
    list_people,
)
from apps.leads.selectors import get_lead_or_none, list_leads
from apps.sales.selectors import get_deal_or_none, list_deals
from apps.tasks.selectors import get_task_or_none, list_tasks

from .models import Activity
from .selectors import get_activity_or_none, list_activities
from .services import log_activity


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
def activity_list_view(request):
    activity_type = request.GET.get("type", "")
    person_id = request.GET.get("person", "")
    company_id = request.GET.get("company", "")
    lead_id = request.GET.get("lead", "")
    deal_id = request.GET.get("deal", "")
    task_id = request.GET.get("task", "")
    search = request.GET.get("q", "")

    activities = list_activities(
        organization=request.organization,
        activity_type=activity_type,
        person_id=person_id,
        company_id=company_id,
        lead_id=lead_id,
        deal_id=deal_id,
        task_id=task_id,
        search=search,
    )
    people = list_people(organization=request.organization)
    companies = list_companies(organization=request.organization)
    leads = list_leads(organization=request.organization)
    deals = list_deals(organization=request.organization)
    tasks = list_tasks(organization=request.organization)

    return render(
        request,
        "pages/activities.html",
        {
            "activities": activities,
            "type_choices": Activity.Type.choices,
            "people": people,
            "companies": companies,
            "leads": leads,
            "deals": deals,
            "tasks": tasks,
            "activity_type": activity_type,
            "person_filter": person_id,
            "company_filter": company_id,
            "lead_filter": lead_id,
            "deal_filter": deal_id,
            "task_filter": task_id,
            "search": search,
        },
    )


@login_required
@require_organization_role("member")
def activity_detail_view(request, activity_id):
    activity = get_activity_or_none(
        organization=request.organization, activity_id=activity_id
    )
    if activity is None:
        raise Http404(_("Activity not found."))
    return render(request, "pages/activity_detail.html", {"activity": activity})


@login_required
@require_organization_role("member")
@require_POST
def activity_create_view(request):
    subject = request.POST.get("subject", "").strip()
    if not subject:
        messages.error(request, _("Subject is required."))
        return _safe_next(request, "activities:list")

    person = None
    person_id = request.POST.get("person_id", "").strip()
    if person_id:
        person = get_person_or_none(organization=request.organization, person_id=person_id)

    company = None
    company_id = request.POST.get("company_id", "").strip()
    if company_id:
        company = get_company_or_none(
            organization=request.organization, company_id=company_id
        )

    lead = None
    lead_id = request.POST.get("lead_id", "").strip()
    if lead_id:
        lead = get_lead_or_none(organization=request.organization, lead_id=lead_id)

    deal = None
    deal_id = request.POST.get("deal_id", "").strip()
    if deal_id:
        deal = get_deal_or_none(organization=request.organization, deal_id=deal_id)

    task = None
    task_id = request.POST.get("task_id", "").strip()
    if task_id:
        task = get_task_or_none(organization=request.organization, task_id=task_id)

    try:
        log_activity(
            organization=request.organization,
            activity_type=request.POST.get("activity_type", Activity.Type.NOTE),
            subject=subject,
            description=request.POST.get("description", ""),
            actor=request.user,
            person=person,
            company=company,
            lead=lead,
            deal=deal,
            task=task,
        )
        messages.success(request, _("Activity recorded."))
    except TenantAccessDeniedError as exc:
        messages.error(request, str(exc))
    return _safe_next(request, "activities:list")
