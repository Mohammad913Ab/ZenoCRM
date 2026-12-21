from django.contrib import admin

from .models import Deal


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    list_display = ("title", "organization", "stage", "amount", "owner", "closed_at")
    list_filter = ("organization", "stage")
    search_fields = ("title", "lost_reason")
