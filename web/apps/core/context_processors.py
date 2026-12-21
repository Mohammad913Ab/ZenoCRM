def tenant_context(request):
    """Expose active organization and user memberships to Django templates."""
    user = getattr(request, "user", None)
    memberships = []
    if user and user.is_authenticated:
        from apps.organizations.models import OrganizationMembership

        memberships = list(
            OrganizationMembership.objects.select_related("organization")
            .filter(user=user, is_active=True, organization__is_active=True)
            .order_by("organization__name")
        )
    return {
        "active_organization": getattr(request, "organization", None),
        "active_membership": getattr(request, "organization_membership", None),
        "user_memberships": memberships,
    }
