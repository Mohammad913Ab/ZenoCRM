import pytest

from apps.core.exceptions import InvalidDealTransitionError
from apps.sales.models import Deal
from apps.sales.services import change_deal_stage
from apps.tasks.models import Task
from apps.tasks.services import toggle_task_completion
from apps.tasks.tasks import send_task_reminder

from .factories import DealFactory, TaskFactory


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
