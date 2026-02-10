from __future__ import annotations
from django.contrib.auth.forms import UserCreationForm
from .forms import SignupForm
from django.contrib.auth import login, logout as auth_logout
from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest, HttpResponse, HttpRequest

def signup(request: HttpRequest) -> HttpResponse:
    """
    Handle user registration.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: The rendered signup page or a redirect to the task list.
    """
    if request.user.is_authenticated:
        return redirect("tasks:list")
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("tasks:list")
    else:
        form = SignupForm()
    return render(request, "accounts/signup.html", {"form": form})

@require_GET
def logout_get(request: HttpRequest) -> HttpResponse:
    """
    Handle user logout via GET request.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: A redirect to the login page.
    """
    auth_logout(request)
    return redirect("accounts:login") 

@login_required
def settings_view(request: HttpRequest) -> HttpResponse:
    """
    Handle user settings (background color and theme).

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: The rendered settings page or a redirect after updating settings.
    """
    if request.method == "POST":
        if "clear" in request.POST:
            request.session.pop("bg_color", None)
            return redirect("accounts:settings")
        if "clear_theme" in request.POST:
            request.session.pop("theme", None)
            return redirect("accounts:settings")

        bg_color = request.POST.get("bg_color", "").strip()
        if bg_color:
            request.session["bg_color"] = bg_color
        elif "bg_color" in request.POST:
            request.session.pop("bg_color", None)

        theme = request.POST.get("theme", "").strip()
        if theme:
            allowed = {"light", "dark", "blue"}
            if theme in allowed:
                request.session["theme"] = theme
            else:
                return HttpResponseBadRequest("Invalid theme")
        
        return redirect("accounts:settings")

    current_color = request.session.get("bg_color", "")
    current_theme = request.session.get("theme", "light")
    return render(request, "accounts/settings.html", {"current_color": current_color, "current_theme": current_theme})

@require_GET
def theme_set(request: HttpRequest, name: str) -> HttpResponse:
    """
    Set the user's theme preference.

    Args:
        request (HttpRequest): The incoming HTTP request.
        name (str): The name of the theme to set ('light', 'dark', or 'blue').

    Returns:
        HttpResponse: A redirect to the previous page or task list, or 400 Bad Request if theme is invalid.
    """
    allowed = {"light", "dark", "blue"}
    if name not in allowed:
        return HttpResponseBadRequest("Invalid theme")
    request.session["theme"] = name
    return redirect(request.META.get("HTTP_REFERER") or "tasks:list")
