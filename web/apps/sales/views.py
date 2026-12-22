from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.activities.models import Activity
from apps.activities.selectors import list_activities
from apps.core.exceptions import InvalidDealTransitionError, TenantAccessDeniedError
from apps.core.permissions import require_organization_role
from apps.customers.selectors import (
    get_company_or_none,
    get_person_or_none,
    list_companies,
    list_people,
)
from apps.organizations.models import OrganizationMembership
from apps.organizations.selectors import list_organization_members
from apps.tasks.models import Task
from apps.tasks.selectors import list_tasks

from .models import Deal
from .selectors import get_deal_or_none, pipeline_summary
from .services import change_deal_stage, create_deal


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
def pipeline_view(request):
    columns = pipeline_summary(organization=request.organization)
    companies = list_companies(organization=request.organization)
    people = list_people(organization=request.organization)
    return render(
        request,
        "pages/pipeline.html",
        {
            "columns": columns,
            "stage_choices": Deal.Stage.choices,
            "companies": companies,
            "people": people,
        },
    )


@login_required
@require_organization_role("member")
def deal_detail_view(request, deal_id):
    deal = get_deal_or_none(organization=request.organization, deal_id=deal_id)
    if deal is None:
        raise Http404(_("Deal not found."))

    activities = list_activities(organization=request.organization, deal_id=str(deal.id))
    tasks = list_tasks(organization=request.organization, deal_id=str(deal.id))
    members = list_organization_members(organization=request.organization).filter(is_active=True)
    return render(
        request,
        "pages/deal_detail.html",
        {
            "deal": deal,
            "stage_choices": Deal.Stage.choices,
            "activity_type_choices": Activity.Type.choices,
            "priority_choices": Task.Priority.choices,
            "role_choices": OrganizationMembership.Role.choices,
            "members": members,
            "activities": activities,
            "tasks": tasks,
        },
    )


@login_required
@require_organization_role("member")
@require_POST
def deal_create_view(request):
    title = request.POST.get("title", "").strip()
    if not title:
        messages.error(request, _("Deal title is required."))
        return redirect("sales:pipeline")

    try:
        amount = Decimal(request.POST.get("amount") or "0")
    except InvalidOperation:
        messages.error(request, _("Enter a valid numeric amount."))
        return redirect("sales:pipeline")

    company = None
    company_id = request.POST.get("company_id", "").strip()
    if company_id:
        company = get_company_or_none(organization=request.organization, company_id=company_id)

    person = None
    person_id = request.POST.get("person_id", "").strip()
    if person_id:
        person = get_person_or_none(organization=request.organization, person_id=person_id)

    try:
        create_deal(
            organization=request.organization,
            title=title,
            amount=amount,
            stage=request.POST.get("stage", Deal.Stage.QUALIFICATION),
            expected_close_date=request.POST.get("expected_close_date") or None,
            person=person,
            company=company,
            owner=request.user,
            notes=request.POST.get("notes", ""),
        )
        messages.success(request, _("Deal created."))
    except (InvalidDealTransitionError, TenantAccessDeniedError) as exc:
        messages.error(request, str(exc))
    return redirect("sales:pipeline")


@login_required
@require_organization_role("member")
@require_POST
def deal_stage_update_view(request, deal_id):
    new_stage = request.POST.get("stage", "").strip()
    lost_reason = request.POST.get("lost_reason", "").strip()
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    try:
        deal = change_deal_stage(
            organization=request.organization,
            deal_id=deal_id,
            new_stage=new_stage,
            actor=request.user,
            lost_reason=lost_reason,
        )
    except (InvalidDealTransitionError, TenantAccessDeniedError) as exc:
        if is_ajax:
            return JsonResponse({"error": str(exc)}, status=400)
        messages.error(request, str(exc))
        return _safe_next(request, "sales:pipeline")

    if is_ajax:
        return JsonResponse(
            {
                "id": str(deal.id),
                "stage": deal.stage,
                "closed_at": deal.closed_at.isoformat() if deal.closed_at else None,
            }
        )
    messages.success(
        request,
        _("Deal moved to %(stage)s.") % {"stage": deal.get_stage_display()},
    )
    return _safe_next(request, "sales:pipeline")
