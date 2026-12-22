from django.db.models import Sum
from django.utils.translation import gettext as _

from apps.activities.models import Activity
from apps.customers.models import Company, Person
from apps.leads.models import Lead
from apps.sales.models import Deal
from apps.tasks.models import Task
from apps.tasks.selectors import overdue_tasks


def get_dashboard_metrics(*, organization) -> dict:
    total_people = Person.objects.for_organization(organization).count()
    total_companies = Company.objects.for_organization(organization).count()

    leads_qs = Lead.objects.for_organization(organization)
    total_leads = leads_qs.count()
    new_leads = leads_qs.filter(status=Lead.Status.NEW).count()
    converted_leads = leads_qs.filter(status=Lead.Status.CONVERTED).count()
    conversion_rate = round((converted_leads / total_leads) * 100, 1) if total_leads else 0.0

    deals_qs = Deal.objects.for_organization(organization)
    active_deals_qs = deals_qs.filter(stage__in=Deal.OPEN_STAGES)
    active_deals_count = active_deals_qs.count()
    pipeline_value = active_deals_qs.aggregate(total=Sum("amount"))["total"] or 0
    won_deals_count = deals_qs.filter(stage=Deal.Stage.WON).count()
    lost_deals_count = deals_qs.filter(stage=Deal.Stage.LOST).count()

    tasks_qs = Task.objects.for_organization(organization)
    open_tasks_count = tasks_qs.filter(status=Task.Status.OPEN).count()
    in_progress_tasks_count = tasks_qs.filter(status=Task.Status.IN_PROGRESS).count()
    completed_tasks_count = tasks_qs.filter(status=Task.Status.COMPLETED).count()
    overdue_count = overdue_tasks(organization=organization).count()

    activities_qs = Activity.objects.for_organization(organization)
    recent_activities = activities_qs.select_related("actor", "person", "company", "task")[:6]

    # Chart.js datasets with translated labels
    pipeline_labels = []
    pipeline_amounts = []
    pipeline_counts = []
    pipeline_keys = []
    for stage_value, stage_label in Deal.Stage.choices:
        stage_qs = deals_qs.filter(stage=stage_value)
        total_amount = stage_qs.aggregate(total=Sum("amount"))["total"] or 0
        pipeline_keys.append(stage_value)
        pipeline_labels.append(str(stage_label))
        pipeline_amounts.append(float(total_amount))
        pipeline_counts.append(stage_qs.count())

    lead_keys = []
    lead_labels = []
    lead_counts = []
    for status_value, status_label in Lead.Status.choices:
        lead_keys.append(status_value)
        lead_labels.append(str(status_label))
        lead_counts.append(leads_qs.filter(status=status_value).count())

    activity_keys = []
    activity_labels = []
    activity_counts = []
    for type_value, type_label in Activity.Type.choices:
        activity_keys.append(type_value)
        activity_labels.append(str(type_label))
        activity_counts.append(activities_qs.filter(activity_type=type_value).count())

    chart_data = {
        "pipeline": {
            "keys": pipeline_keys,
            "labels": pipeline_labels,
            "amounts": pipeline_amounts,
            "counts": pipeline_counts,
        },
        "leads": {
            "keys": lead_keys,
            "labels": lead_labels,
            "counts": lead_counts,
        },
        "tasks": {
            "keys": ["open", "in_progress", "completed", "overdue"],
            "labels": [
                _("Open"),
                _("In Progress"),
                _("Completed"),
                _("Overdue"),
            ],
            "counts": [
                open_tasks_count,
                in_progress_tasks_count,
                completed_tasks_count,
                overdue_count,
            ],
        },
        "activities": {
            "keys": activity_keys,
            "labels": activity_labels,
            "counts": activity_counts,
        },
        "currency_label": _("Amount"),
        "deals_label": _("Deals"),
    }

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
        "open_tasks": open_tasks_count,
        "in_progress_tasks": in_progress_tasks_count,
        "recent_activities": recent_activities,
        "chart_data": chart_data,
    }
