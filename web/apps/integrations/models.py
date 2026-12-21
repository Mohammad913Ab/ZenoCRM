from django.db import models

from apps.core.models import TenantScopedModel


class WebhookEvent(TenantScopedModel):
    """Stores outbound/inbound integration event records per organization."""

    provider = models.CharField(max_length=50)
    event_type = models.CharField(max_length=100)
    payload = models.JSONField(default=dict)
    processed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.provider}:{self.event_type}"
