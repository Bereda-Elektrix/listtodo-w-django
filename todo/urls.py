from django.contrib import admin
from django.urls import path, include
from accounts.views import signup, logout_get, settings_view, theme_set

from django.contrib import admin
from django.urls import path, include
from accounts.views import signup, logout_get

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/signup/", signup, name="signup"),
    path("accounts/logout/", logout_get, name="logout"),  # GET działa
    path("accounts/settings/", settings_view, name="settings"),
    path("accounts/theme/<str:name>/", theme_set, name="theme_set"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("tasks.urls")),
]
