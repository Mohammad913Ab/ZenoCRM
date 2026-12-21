from django.urls import path

from . import views

app_name = "tasks"

urlpatterns = [
    path("", views.task_list_view, name="list"),
    path("create/", views.task_create_view, name="create"),
    path("<uuid:task_id>/toggle/", views.task_toggle_view, name="toggle"),
]
