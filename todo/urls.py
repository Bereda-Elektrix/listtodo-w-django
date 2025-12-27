from django.contrib import admin
from django.urls import path, include

# Accounts moved to Accounts/urls.py

urlpatterns = [
    path("admin/", admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path("", include("tasks.urls")),
]
