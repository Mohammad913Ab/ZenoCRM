from django.urls import path

from .api_views import LeadCaptureAPIView

app_name = "leads_api"

urlpatterns = [
    path("capture/", LeadCaptureAPIView.as_view(), name="capture"),
]
