from django.urls import path

from . import views

app_name = "organizations"

urlpatterns = [
    path("", views.organization_list_view, name="list"),
    path("create/", views.organization_create_view, name="create"),
    path("switch/", views.organization_switch_view, name="switch"),
    path("members/add/", views.member_add_view, name="member_add"),
    path(
        "members/<uuid:membership_id>/role/",
        views.member_role_update_view,
        name="member_role",
    ),
    path(
        "members/<uuid:membership_id>/toggle/",
        views.member_toggle_view,
        name="member_toggle",
    ),
]
