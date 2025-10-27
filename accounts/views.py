from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login, logout as auth_logout
from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET


def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("tasks:list")
    else:
        form = UserCreationForm()
    return render(request, "accounts/signup.html", {"form": form})


@require_GET
def logout_get(request):
    auth_logout(request)          # wyloguj
    return redirect("login")      # przekieruj na logowanie
