from django.urls import path

from . import views

app_name = "activities"

urlpatterns = [
    path("", views.activity_list_view, name="list"),
    path("create/", views.activity_create_view, name="create"),
    path("<uuid:activity_id>/", views.activity_detail_view, name="detail"),
]
