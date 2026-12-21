from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.exceptions import InvalidDealTransitionError, TenantAccessDeniedError
from apps.core.permissions import require_organization_role

from .models import Deal
from .selectors import pipeline_summary
from .services import change_deal_stage, create_deal


@login_required
@require_organization_role("member")
def pipeline_view(request):
    columns = pipeline_summary(organization=request.organization)
    return render(
        request,
        "pages/pipeline.html",
        {"columns": columns, "stage_choices": Deal.Stage.choices},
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

    create_deal(
        organization=request.organization,
        title=title,
        amount=amount,
        stage=request.POST.get("stage", Deal.Stage.QUALIFICATION),
        expected_close_date=request.POST.get("expected_close_date") or None,
        owner=request.user,
        notes=request.POST.get("notes", ""),
    )
    messages.success(request, _("Deal created."))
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
        return redirect("sales:pipeline")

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
    return redirect("sales:pipeline")
