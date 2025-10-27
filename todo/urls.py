from django.contrib import admin
from django.urls import path, include
from accounts.views import signup, logout_get

from django.contrib import admin
from django.urls import path, include
from accounts.views import signup, logout_get

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/signup/", signup, name="signup"),
    path("accounts/logout/", logout_get, name="logout"),  # GET działa
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("tasks.urls")),
]

