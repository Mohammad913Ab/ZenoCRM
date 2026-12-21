import factory

from apps.accounts.models import User
from apps.customers.models import Company, Person
from apps.leads.models import Lead
from apps.organizations.models import Organization, OrganizationMembership
from apps.sales.models import Deal
from apps.tasks.models import Task


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"user{n}@example.com")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    password = factory.PostGenerationMethodCall("set_password", "StrongPass123!")


class OrganizationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Organization

    name = factory.Sequence(lambda n: f"Organization {n}")
    slug = factory.Sequence(lambda n: f"organization-{n}")


class MembershipFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = OrganizationMembership

    user = factory.SubFactory(UserFactory)
    organization = factory.SubFactory(OrganizationFactory)
    role = OrganizationMembership.Role.MEMBER
    is_active = True


class CompanyFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Company

    organization = factory.SubFactory(OrganizationFactory)
    name = factory.Sequence(lambda n: f"Company {n}")
    industry = "Software"


class PersonFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Person

    organization = factory.SubFactory(OrganizationFactory)
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    email = factory.Sequence(lambda n: f"person{n}@example.com")


class LeadFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Lead

    organization = factory.SubFactory(OrganizationFactory)
    title = factory.Sequence(lambda n: f"Lead {n}")
    first_name = "Alex"
    last_name = "Morgan"
    email = factory.Sequence(lambda n: f"lead{n}@example.com")
    company_name = "Prospect Co"
    status = Lead.Status.NEW


class DealFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Deal

    organization = factory.SubFactory(OrganizationFactory)
    title = factory.Sequence(lambda n: f"Deal {n}")
    amount = 10000
    stage = Deal.Stage.QUALIFICATION


class TaskFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Task

    organization = factory.SubFactory(OrganizationFactory)
    title = factory.Sequence(lambda n: f"Task {n}")
    priority = Task.Priority.MEDIUM
