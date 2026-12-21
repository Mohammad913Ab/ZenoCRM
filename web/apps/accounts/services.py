from django.db import transaction

from apps.organizations.services import create_organization_with_owner

from .models import User


@transaction.atomic
def register_user_with_organization(
    *,
    email: str,
    password: str,
    organization_name: str,
    first_name: str = "",
    last_name: str = "",
):
    user = User.objects.create_user(
        email=email,
        password=password,
        first_name=first_name.strip(),
        last_name=last_name.strip(),
    )
    organization, membership = create_organization_with_owner(
        name=organization_name,
        owner=user,
    )
    return user, organization, membership
