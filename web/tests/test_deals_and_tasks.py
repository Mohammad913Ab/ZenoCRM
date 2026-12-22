import pytest
from django.urls import reverse

from apps.activities.models import Activity
from apps.activities.selectors import list_activities
from apps.activities.services import log_activity
from apps.core.exceptions import InvalidDealTransitionError, TenantAccessDeniedError
from apps.leads.models import Lead
from apps.organizations.models import OrganizationMembership
from apps.sales.models import Deal
from apps.sales.services import change_deal_stage
from apps.tasks.models import Task
from apps.tasks.selectors import list_tasks
from apps.tasks.services import create_task, set_task_status, toggle_task_completion
from apps.tasks.tasks import send_task_reminder

from .factories import DealFactory, LeadFactory, PersonFactory, TaskFactory


@pytest.mark.django_db
def test_marking_deal_lost_requires_reason(org_a, owner_a):
    deal = DealFactory(organization=org_a)

    with pytest.raises(InvalidDealTransitionError):
        change_deal_stage(
            organization=org_a,
            deal_id=deal.id,
            new_stage=Deal.Stage.LOST,
            actor=owner_a,
            lost_reason="",
        )


@pytest.mark.django_db
def test_marking_deal_won_records_close_metadata(org_a, owner_a):
    deal = DealFactory(organization=org_a)

    updated = change_deal_stage(
        organization=org_a,
        deal_id=deal.id,
        new_stage=Deal.Stage.WON,
        actor=owner_a,
    )

    assert updated.stage == Deal.Stage.WON
    assert updated.closed_by == owner_a
    assert updated.closed_at is not None


@pytest.mark.django_db
def test_task_toggle_and_tenant_scoped_reminder(org_a, org_b):
    task = TaskFactory(organization=org_a)

    # Wrong tenant ID must not dispatch reminder
    assert send_task_reminder.run(str(org_b.id), str(task.id)) is False
    task.refresh_from_db()
    assert task.reminder_sent is False

    # Correct tenant ID dispatches reminder once
    assert send_task_reminder.run(str(org_a.id), str(task.id)) is True
    task.refresh_from_db()
    assert task.reminder_sent is True
    assert send_task_reminder.run(str(org_a.id), str(task.id)) is False

    toggled = toggle_task_completion(organization=org_a, task_id=task.id)
    assert toggled.status == Task.Status.COMPLETED
    assert toggled.completed_at is not None


@pytest.mark.django_db
def test_task_status_in_progress_and_role_group_filtering(org_a, owner_a):
    person = PersonFactory(organization=org_a)
    task = create_task(
        organization=org_a,
        title="Review contract",
        priority=Task.Priority.HIGH,
        assigned_role=OrganizationMembership.Role.ADMIN,
        person=person,
    )
    updated = set_task_status(
        organization=org_a,
        task_id=task.id,
        status=Task.Status.IN_PROGRESS,
    )
    assert updated.status == Task.Status.IN_PROGRESS
    assert updated.completed_at is None

    filtered = list_tasks(
        organization=org_a,
        status=Task.Status.IN_PROGRESS,
        assigned_role=OrganizationMembership.Role.ADMIN,
        person_id=str(person.id),
        current_user=owner_a,
    )
    assert list(filtered) == [task]


@pytest.mark.django_db
def test_activity_links_to_person_and_task_with_filtering(org_a, org_b, owner_a):
    person = PersonFactory(organization=org_a)
    task_a = TaskFactory(organization=org_a)
    task_b = TaskFactory(organization=org_b)

    with pytest.raises(TenantAccessDeniedError):
        log_activity(
            organization=org_a,
            activity_type=Activity.Type.CALL,
            subject="Cross-tenant task link",
            actor=owner_a,
            task=task_b,
        )

    linked = log_activity(
        organization=org_a,
        activity_type=Activity.Type.CALL,
        subject="Follow-up call",
        actor=owner_a,
        person=person,
        task=task_a,
    )
    log_activity(
        organization=org_a,
        activity_type=Activity.Type.NOTE,
        subject="Standalone note",
        actor=owner_a,
    )

    assert list(list_activities(organization=org_a, task_id=str(task_a.id))) == [linked]
    assert list(list_activities(organization=org_a, person_id=str(person.id))) == [linked]


@pytest.mark.django_db
def test_entity_detail_views_are_tenant_scoped(client, org_a, org_b, owner_a):
    lead_a = LeadFactory(organization=org_a, status=Lead.Status.NEW)
    lead_b = LeadFactory(organization=org_b, status=Lead.Status.NEW)
    deal_a = DealFactory(organization=org_a)
    deal_b = DealFactory(organization=org_b)
    task_a = TaskFactory(organization=org_a)
    task_b = TaskFactory(organization=org_b)
    act_a = log_activity(organization=org_a, activity_type=Activity.Type.NOTE, subject="Note A")
    act_b = log_activity(organization=org_b, activity_type=Activity.Type.NOTE, subject="Note B")

    client.force_login(owner_a)
    assert client.get(reverse("leads:detail", args=[lead_a.id])).status_code == 200
    assert client.get(reverse("leads:detail", args=[lead_b.id])).status_code == 404
    assert client.get(reverse("sales:deal_detail", args=[deal_a.id])).status_code == 200
    assert client.get(reverse("sales:deal_detail", args=[deal_b.id])).status_code == 404
    assert client.get(reverse("tasks:detail", args=[task_a.id])).status_code == 200
    assert client.get(reverse("tasks:detail", args=[task_b.id])).status_code == 404
    assert client.get(reverse("activities:detail", args=[act_a.id])).status_code == 200
    assert client.get(reverse("activities:detail", args=[act_b.id])).status_code == 404
