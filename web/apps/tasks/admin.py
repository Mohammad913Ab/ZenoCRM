from django.contrib import admin

from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "organization", "status", "priority", "due_date", "reminder_sent")
    list_filter = ("organization", "status", "priority", "reminder_sent")
    search_fields = ("title", "description")
