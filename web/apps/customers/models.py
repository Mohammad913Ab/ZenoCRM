from django.conf import settings
from django.db import models

from apps.core.fields import NormalizedEmailField, phone_validator
from apps.core.models import TenantScopedModel


class Company(TenantScopedModel):
    """Legal entity or business customer owned by a single organization."""

    name = models.CharField(max_length=200)
    legal_name = models.CharField(max_length=255, blank=True)
    registration_number = models.CharField(max_length=100, blank=True)
    industry = models.CharField(max_length=120, blank=True)
    website = models.URLField(blank=True)
    phone = models.CharField(max_length=30, blank=True, validators=[phone_validator])
    email = NormalizedEmailField(blank=True)
    city = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_companies",
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "companies"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"],
                name="unique_company_name_per_org",
            )
        ]

    def __str__(self) -> str:
        return self.name


class Person(TenantScopedModel):
    """Individual contact or natural-person customer owned by a single organization."""

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)
    email = NormalizedEmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True, validators=[phone_validator])
    job_title = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_people",
    )
    companies = models.ManyToManyField(
        Company,
        through="PersonCompanyRelation",
        related_name="people",
        blank=True,
    )

    class Meta:
        ordering = ["first_name", "last_name"]
        verbose_name_plural = "people"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "email"],
                condition=~models.Q(email=""),
                name="unique_person_email_per_org",
            )
        ]

    def __str__(self) -> str:
        return self.full_name

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


class PersonCompanyRelation(TenantScopedModel):
    """Links a Person to one or more Companies with role metadata within the same organization."""

    person = models.ForeignKey(
        Person,
        on_delete=models.CASCADE,
        related_name="company_relations",
    )
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="person_relations",
    )
    role_title = models.CharField(max_length=120, blank=True)
    is_primary = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "person", "company"],
                name="unique_person_company_per_org",
            )
        ]

    def __str__(self) -> str:
        return f"{self.person} at {self.company}"
