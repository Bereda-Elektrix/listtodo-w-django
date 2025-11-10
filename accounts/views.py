from django.contrib.auth.forms import UserCreationForm
from .forms import SignupForm
from django.contrib.auth import login, logout as auth_logout
from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest


def signup(request):
    # Zablokuj rejestrację dla zalogowanych użytkowników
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
def logout_get(request):
    auth_logout(request)          # wyloguj
    return redirect("login")      # przekieruj na logowanie


@login_required
def settings_view(request):
    if request.method == "POST":
        # Obsługa czyszczenia ustawień
        if "clear" in request.POST:
            request.session.pop("bg_color", None)
            return redirect("settings")
        if "clear_theme" in request.POST:
            request.session.pop("theme", None)
            return redirect("settings")

        # Zapis koloru tła (jeśli przesłany)
        bg_color = request.POST.get("bg_color", "").strip()
        if bg_color:
            request.session["bg_color"] = bg_color
        elif "bg_color" in request.POST:
            request.session.pop("bg_color", None)

        # Zapis motywu (jeśli przesłany)
        theme = request.POST.get("theme", "").strip()
        if theme:
            allowed = {"light", "dark", "blue"}
            if theme in allowed:
                request.session["theme"] = theme
            else:
                return HttpResponseBadRequest("Invalid theme")
        return redirect("settings")

    current_color = request.session.get("bg_color", "")
    current_theme = request.session.get("theme", "light")
    return render(request, "accounts/settings.html", {"current_color": current_color, "current_theme": current_theme})


@require_GET
def theme_set(request, name: str):
    allowed = {"light", "dark", "blue"}
    if name not in allowed:
        return HttpResponseBadRequest("Invalid theme")
    request.session["theme"] = name
    return redirect(request.META.get("HTTP_REFERER") or "tasks:list")
