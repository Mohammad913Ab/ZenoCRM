from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import User
from .services import register_user_with_organization


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect("dashboard:home")
        messages.error(request, "Invalid email or password.")

    return render(request, "pages/login.html")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        organization_name = request.POST.get("organization_name", "").strip()
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()

        if not email or not password or not organization_name:
            messages.error(request, "Email, password, and organization name are required.")
        elif User.objects.filter(email=email).exists():
            messages.error(request, "An account with this email already exists.")
        elif len(password) < 8:
            messages.error(request, "Password must be at least 8 characters long.")
        else:
            user, org, _ = register_user_with_organization(
                email=email,
                password=password,
                organization_name=organization_name,
                first_name=first_name,
                last_name=last_name,
            )
            login(request, user)
            request.session["active_organization_id"] = str(org.id)
            messages.success(request, f"Welcome to {org.name}.")
            return redirect("dashboard:home")

    return render(request, "pages/register.html")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("accounts:login")
