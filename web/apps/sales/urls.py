from django.urls import path

from . import views

app_name = "sales"

urlpatterns = [
    path("", views.pipeline_view, name="pipeline"),
    path("deals/create/", views.deal_create_view, name="deal_create"),
    path("deals/<uuid:deal_id>/stage/", views.deal_stage_update_view, name="deal_stage"),
]
