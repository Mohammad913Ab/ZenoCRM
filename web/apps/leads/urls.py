from django.urls import path

from . import views

app_name = "leads"

urlpatterns = [
    path("", views.lead_list_view, name="list"),
    path("create/", views.lead_create_view, name="create"),
    path("<uuid:lead_id>/", views.lead_detail_view, name="detail"),
    path("<uuid:lead_id>/status/", views.lead_status_view, name="status"),
    path("<uuid:lead_id>/convert/", views.lead_convert_view, name="convert"),
]
