from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.activities.models import Activity
from apps.activities.selectors import list_activities
from apps.core.permissions import require_organization_role
from apps.organizations.models import OrganizationMembership
from apps.organizations.selectors import list_organization_members
from apps.sales.selectors import list_deals
from apps.tasks.models import Task
from apps.tasks.selectors import list_tasks

from .selectors import (
    get_company_or_none,
    get_person_or_none,
    list_companies,
    list_people,
)
from .services import create_company, create_person


@login_required
@require_organization_role("member")
def customer_list_view(request):
    search = request.GET.get("q", "")
    people = list_people(organization=request.organization, search=search)
    companies = list_companies(organization=request.organization, search=search)
    return render(
        request,
        "pages/customers.html",
        {"people": people, "companies": companies, "search": search},
    )


@login_required
@require_organization_role("member")
@require_POST
def person_create_view(request):
    first_name = request.POST.get("first_name", "").strip()
    if not first_name:
        messages.error(request, _("First name is required."))
        return redirect("customers:list")

    company = None
    company_id = request.POST.get("company_id", "").strip()
    if company_id:
        company = get_company_or_none(
            organization=request.organization,
            company_id=company_id,
        )

    create_person(
        organization=request.organization,
        first_name=first_name,
        last_name=request.POST.get("last_name", ""),
        email=request.POST.get("email", ""),
        phone=request.POST.get("phone", ""),
        job_title=request.POST.get("job_title", ""),
        notes=request.POST.get("notes", ""),
        assigned_to=request.user,
        company=company,
    )
    messages.success(request, _("Person created."))
    return redirect("customers:list")


@login_required
@require_organization_role("member")
@require_POST
def company_create_view(request):
    name = request.POST.get("name", "").strip()
    if not name:
        messages.error(request, _("Company name is required."))
        return redirect("customers:list")

    create_company(
        organization=request.organization,
        name=name,
        legal_name=request.POST.get("legal_name", ""),
        industry=request.POST.get("industry", ""),
        website=request.POST.get("website", ""),
        phone=request.POST.get("phone", ""),
        email=request.POST.get("email", ""),
        city=request.POST.get("city", ""),
        notes=request.POST.get("notes", ""),
        assigned_to=request.user,
    )
    messages.success(request, _("Company created."))
    return redirect("customers:list")


@login_required
@require_organization_role("member")
def person_detail_view(request, person_id):
    person = get_person_or_none(organization=request.organization, person_id=person_id)
    if person is None:
        raise Http404(_("Person not found."))
    activities = list_activities(organization=request.organization, person_id=str(person.id))
    tasks = list_tasks(organization=request.organization, person_id=str(person.id))
    deals = list_deals(organization=request.organization).filter(person=person)
    members = list_organization_members(organization=request.organization).filter(is_active=True)
    return render(
        request,
        "pages/person_detail.html",
        {
            "person": person,
            "activities": activities,
            "tasks": tasks,
            "deals": deals,
            "members": members,
            "activity_type_choices": Activity.Type.choices,
            "priority_choices": Task.Priority.choices,
            "role_choices": OrganizationMembership.Role.choices,
        },
    )


@login_required
@require_organization_role("member")
def company_detail_view(request, company_id):
    company = get_company_or_none(organization=request.organization, company_id=company_id)
    if company is None:
        raise Http404(_("Company not found."))
    activities = list_activities(organization=request.organization, company_id=str(company.id))
    deals = list_deals(organization=request.organization).filter(company=company)
    return render(
        request,
        "pages/company_detail.html",
        {
            "company": company,
            "activities": activities,
            "deals": deals,
            "activity_type_choices": Activity.Type.choices,
        },
    )
