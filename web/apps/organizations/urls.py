from django.urls import path

from . import views

app_name = "organizations"

urlpatterns = [
    path("", views.organization_list_view, name="list"),
    path("create/", views.organization_create_view, name="create"),
    path("switch/", views.organization_switch_view, name="switch"),
]
