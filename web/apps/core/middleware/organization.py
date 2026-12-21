SESSION_ORG_KEY = "active_organization_id"


class ActiveOrganizationMiddleware:
    """Resolve and validate the user's active organization strictly from memberships."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.organization = None
        request.organization_membership = None

        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            from apps.organizations.models import OrganizationMembership

            memberships = (
                OrganizationMembership.objects.select_related("organization")
                .filter(user=user, is_active=True, organization__is_active=True)
                .order_by("created_at")
            )

            selected_id = request.session.get(SESSION_ORG_KEY)
            active_membership = None
            if selected_id:
                active_membership = memberships.filter(organization_id=selected_id).first()

            if active_membership is None:
                active_membership = memberships.first()
                if active_membership is not None:
                    request.session[SESSION_ORG_KEY] = str(active_membership.organization_id)
                elif SESSION_ORG_KEY in request.session:
                    del request.session[SESSION_ORG_KEY]

            if active_membership is not None:
                request.organization = active_membership.organization
                request.organization_membership = active_membership

        return self.get_response(request)
