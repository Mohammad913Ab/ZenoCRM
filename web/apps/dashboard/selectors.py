from django.db.models import Sum

from apps.activities.models import Activity
from apps.customers.models import Company, Person
from apps.leads.models import Lead
from apps.sales.models import Deal
from apps.tasks.selectors import overdue_tasks


def get_dashboard_metrics(*, organization) -> dict:
    total_people = Person.objects.for_organization(organization).count()
    total_companies = Company.objects.for_organization(organization).count()
    total_leads = Lead.objects.for_organization(organization).count()
    new_leads = Lead.objects.for_organization(organization).filter(status=Lead.Status.NEW).count()
    converted_leads = (
        Lead.objects.for_organization(organization)
        .filter(status=Lead.Status.CONVERTED)
        .count()
    )
    conversion_rate = round((converted_leads / total_leads) * 100, 1) if total_leads else 0.0

    deals_qs = Deal.objects.for_organization(organization)
    active_deals_qs = deals_qs.filter(stage__in=Deal.OPEN_STAGES)
    active_deals_count = active_deals_qs.count()
    pipeline_value = active_deals_qs.aggregate(total=Sum("amount"))["total"] or 0
    won_deals_count = deals_qs.filter(stage=Deal.Stage.WON).count()
    lost_deals_count = deals_qs.filter(stage=Deal.Stage.LOST).count()
    overdue_count = overdue_tasks(organization=organization).count()

    recent_activities = (
        Activity.objects.for_organization(organization)
        .select_related("actor")[:6]
    )

    return {
        "total_customers": total_people + total_companies,
        "total_people": total_people,
        "total_companies": total_companies,
        "new_leads": new_leads,
        "active_deals": active_deals_count,
        "pipeline_value": pipeline_value,
        "won_deals": won_deals_count,
        "lost_deals": lost_deals_count,
        "conversion_rate": conversion_rate,
        "overdue_tasks": overdue_count,
        "recent_activities": recent_activities,
    }
