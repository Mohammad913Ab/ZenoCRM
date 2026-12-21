import pytest

from apps.organizations.models import OrganizationMembership

from .factories import MembershipFactory, OrganizationFactory, UserFactory


@pytest.fixture
def org_a(db):
    return OrganizationFactory(name="Alpha Corp", slug="alpha-corp")


@pytest.fixture
def org_b(db):
    return OrganizationFactory(name="Beta LLC", slug="beta-llc")


@pytest.fixture
def owner_a(db, org_a):
    user = UserFactory(email="owner@alpha.example")
    MembershipFactory(user=user, organization=org_a, role=OrganizationMembership.Role.OWNER)
    return user


@pytest.fixture
def owner_b(db, org_b):
    user = UserFactory(email="owner@beta.example")
    MembershipFactory(user=user, organization=org_b, role=OrganizationMembership.Role.OWNER)
    return user
