from django.urls import path

from . import views

app_name = "customers"

urlpatterns = [
    path("", views.customer_list_view, name="list"),
    path("people/create/", views.person_create_view, name="person_create"),
    path("people/<uuid:person_id>/", views.person_detail_view, name="person_detail"),
    path("companies/create/", views.company_create_view, name="company_create"),
    path("companies/<uuid:company_id>/", views.company_detail_view, name="company_detail"),
]
