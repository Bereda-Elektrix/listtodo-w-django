from django.urls import path, include
from django.contrib.auth import views as auth_views
from . import views

# This was moved here to test account signup, etc.:
app_name = "accounts"

urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("logout/", views.logout_get, name="logout_get"), 
    path("settings/", views.settings_view, name="settings"),
    path("theme/<str:name>/", views.theme_set, name="theme_set"),
    path(
        "password_change/", 
        auth_views.PasswordChangeView.as_view(
            success_url="/accounts/password_change/done/"
        ), 
        name="password_change"
    ),
    path("", include("django.contrib.auth.urls")),
]