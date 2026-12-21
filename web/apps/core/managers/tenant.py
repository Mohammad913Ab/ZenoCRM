from django.db import models


class TenantQuerySet(models.QuerySet):
    """QuerySet helper enforcing explicit organization scoping."""

    def for_organization(self, organization):
        if organization is None:
            return self.none()
        return self.filter(organization=organization)

    def for_organization_id(self, organization_id):
        if not organization_id:
            return self.none()
        return self.filter(organization_id=organization_id)


class TenantManager(models.Manager):
    """Default manager providing tenant-scoped query helpers."""

    def get_queryset(self) -> TenantQuerySet:
        return TenantQuerySet(self.model, using=self._db)

    def for_organization(self, organization) -> TenantQuerySet:
        return self.get_queryset().for_organization(organization)

    def for_organization_id(self, organization_id) -> TenantQuerySet:
        return self.get_queryset().for_organization_id(organization_id)
