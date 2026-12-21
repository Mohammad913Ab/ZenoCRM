from django.contrib import admin

from .models import Company, Person, PersonCompanyRelation


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "industry", "city", "created_at")
    list_filter = ("organization", "industry")
    search_fields = ("name", "legal_name", "email")


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "email", "organization", "created_at")
    list_filter = ("organization",)
    search_fields = ("first_name", "last_name", "email")


@admin.register(PersonCompanyRelation)
class PersonCompanyRelationAdmin(admin.ModelAdmin):
    list_display = ("person", "company", "role_title", "is_primary", "organization")
    list_filter = ("organization", "is_primary")
