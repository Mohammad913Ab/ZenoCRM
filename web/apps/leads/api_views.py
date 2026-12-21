from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.organizations.selectors import get_organization_by_token

from .models import Lead
from .serializers import LeadCaptureSerializer, LeadResponseSerializer
from .services import create_lead


class LeadCaptureThrottle(AnonRateThrottle):
    scope = "lead_capture"


class LeadCaptureAPIView(APIView):
    """Public rate-limited endpoint accepting website leads scoped by organization token."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LeadCaptureThrottle]

    @extend_schema(
        request=LeadCaptureSerializer,
        responses={201: LeadResponseSerializer},
        description="Submit a new lead using an organization's X-Organization-Token header.",
    )
    def post(self, request):
        token = request.headers.get("X-Organization-Token", "").strip()
        organization = get_organization_by_token(token=token)
        if organization is None:
            return Response(
                {"detail": "Invalid or missing organization token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        serializer = LeadCaptureSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        lead = create_lead(
            organization=organization,
            source=Lead.Source.API,
            **serializer.validated_data,
        )
        return Response(
            LeadResponseSerializer(lead).data,
            status=status.HTTP_201_CREATED,
        )
