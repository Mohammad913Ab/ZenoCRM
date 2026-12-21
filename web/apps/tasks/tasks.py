import logging

from celery import shared_task
from django.utils import timezone

from .models import Task

logger = logging.getLogger("apps.tasks")


@shared_task(bind=True, max_retries=3)
def send_task_reminder(self, organization_id: str, task_id: str) -> bool:
    """Explicitly pass and re-validate organization_id inside async worker execution."""
    task = (
        Task.objects.for_organization_id(organization_id)
        .select_related("assigned_to", "organization")
        .filter(pk=task_id)
        .exclude(status=Task.Status.COMPLETED)
        .first()
    )
    if task is None or task.reminder_sent:
        return False

    logger.info(
        "Reminder dispatched task_id=%s org_id=%s assignee=%s",
        task.id,
        task.organization_id,
        task.assigned_to_id,
    )
    task.reminder_sent = True
    task.save(update_fields=["reminder_sent", "updated_at"])
    return True


@shared_task
def dispatch_due_task_reminders() -> int:
    """Periodic Celery Beat task enqueueing reminders for due/overdue open tasks."""
    today = timezone.localdate()
    due_tasks = (
        Task.objects.exclude(status=Task.Status.COMPLETED)
        .filter(reminder_sent=False, due_date__lte=today)
        .values_list("organization_id", "id")
    )
    count = 0
    for org_id, task_id in due_tasks:
        send_task_reminder.delay(str(org_id), str(task_id))
        count += 1
    logger.info("Enqueued %s due task reminders", count)
    return count
