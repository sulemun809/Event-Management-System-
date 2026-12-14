from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from .forms import SocietyMemberSignupForm
from .models import SocietyMember


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SocietyMemberSignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your Society Member account has been created. Please log in.")
        return redirect("login")
    return render(request, "accounts/signup.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    if request.method == "POST":
        user = authenticate(request, username=request.POST.get("username", "").strip(), password=request.POST.get("password", ""))
        if user is not None:
            login(request, user)
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            ):
                return redirect(next_url)
            return redirect("dashboard")
        messages.error(request, "The username or password is incorrect.")
    return render(request, "accounts/login.html")


@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        messages.success(request, "You have been logged out.")
        return redirect("login")
    return redirect("dashboard")


@login_required
def dashboard(request):
    if request.user.is_superuser or request.user.is_staff:
        return redirect("admin:index")
    if request.user.role == SocietyMember.Role.HOD:
        if not hasattr(request.user, "hod_profile"):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied("This HOD account has not been configured.")
        try:
            request.user.hod_profile.department
        except Exception as exc:
            from accounts.models import Department
            if isinstance(exc, Department.DoesNotExist):
                from django.core.exceptions import PermissionDenied
                raise PermissionDenied("This HOD account has not been assigned to a department.")
            raise
        return redirect("hod_dashboard")
    if request.user.role == SocietyMember.Role.EWING:
        if not hasattr(request.user, "ewing_profile"):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied("This E-Wing account has not been configured.")
        return redirect("ewing_dashboard")
    return redirect("home")


@login_required
def profile(request):
    if request.user.role != SocietyMember.Role.SOCIETY_MEMBER:
        return redirect("dashboard")
    return render(request, "accounts/profile.html")
