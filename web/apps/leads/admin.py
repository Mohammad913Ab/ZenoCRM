from django.contrib import admin

from .models import Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("title", "organization", "status", "source", "assigned_to", "created_at")
    list_filter = ("organization", "status", "source")
    search_fields = ("title", "first_name", "last_name", "email", "company_name")
