from django.db.models import QuerySet, Sum

from .models import Deal


def list_deals(*, organization, stage: str = "") -> QuerySet[Deal]:
    qs = Deal.objects.for_organization(organization).select_related(
        "person", "company", "owner", "closed_by"
    )
    if stage:
        qs = qs.filter(stage=stage)
    return qs


def get_deal_or_none(*, organization, deal_id) -> Deal | None:
    return (
        Deal.objects.for_organization(organization)
        .select_related("person", "company", "owner", "closed_by")
        .filter(pk=deal_id)
        .first()
    )


def pipeline_summary(*, organization) -> list[dict]:
    deals = list(list_deals(organization=organization))
    columns = []
    for stage_value, stage_label in Deal.Stage.choices:
        stage_deals = [d for d in deals if d.stage == stage_value]
        total = sum(d.amount for d in stage_deals)
        columns.append(
            {
                "stage": stage_value,
                "label": str(stage_label),
                "deals": stage_deals,
                "total": total,
            }
        )
    return columns


def active_pipeline_total(*, organization):
    result = (
        Deal.objects.for_organization(organization)
        .filter(stage__in=Deal.OPEN_STAGES)
        .aggregate(total=Sum("amount"))
    )
    return result["total"] or 0
