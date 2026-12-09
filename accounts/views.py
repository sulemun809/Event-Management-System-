from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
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
        return redirect("hod_dashboard")
    if request.user.role == SocietyMember.Role.EWING:
        return redirect("ewing_dashboard")
    return redirect("home")


@login_required
def profile(request):
    if request.user.role != SocietyMember.Role.SOCIETY_MEMBER:
        return redirect("dashboard")
    return render(request, "accounts/profile.html")
