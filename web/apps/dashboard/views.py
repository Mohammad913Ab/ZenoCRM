from django.contrib.auth.decorators import login_required
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render

from .selectors import get_dashboard_metrics


def health_check_view(request):
    """Lightweight health endpoint verifying database connectivity."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse({"status": "ok", "database": "ok"})
    except Exception:
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)


@login_required
def dashboard_home_view(request):
    if request.organization is None:
        return render(request, "pages/no_organization.html")
    metrics = get_dashboard_metrics(organization=request.organization)
    return render(request, "pages/dashboard.html", {"metrics": metrics})
