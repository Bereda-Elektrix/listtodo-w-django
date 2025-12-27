from django.urls import path, include
from . import views

# This was moved here to test account signup, etc.:
app_name = "accounts"

urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("logout/", views.logout_get, name="logout_get"), 
    path("settings/", views.settings_view, name="settings"),
    path("theme/<str:name>/", views.theme_set, name="theme_set"),
    path("", include("django.contrib.auth.urls")),
]