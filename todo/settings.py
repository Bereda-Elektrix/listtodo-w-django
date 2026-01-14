from pathlib import Path
import os
BASE_DIR = Path(__file__).resolve().parent.parent
IS_AZURE = 'WEBSITE_INSTANCE_ID' in os.environ

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "tasks",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],  # <-- tu dodajemy własny katalog szablonów
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "tasks.context_processors.calendar_nav"
            ],
        },
    },
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",      # <-- musi być PRZED auth
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",   # <-- wymagane
    "django.contrib.messages.middleware.MessageMiddleware",      # <-- wymagane
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
DATABASES = {
    'default': {
        'ENGINE': 'mssql',
        'NAME': 'ListToDoDB',
        'HOST': 'listtodo.database.windows.net',
        'PORT': '1433',
        'USER': '',
        'PASSWORD': '',
        'OPTIONS': {
            'driver': 'ODBC Driver 18 for SQL Server',
            'extra_params': (
                'Authentication=ActiveDirectoryMsi;'
                'Trusted_Connection=no;'
                'Encrypt=yes;'
                'TrustServerCertificate=no;'
                if IS_AZURE else
                'Authentication=ActiveDirectoryInteractive;'
                'Trusted_Connection=no;'
                'Encrypt=yes;'
                'TrustServerCertificate=yes;'
            ),
        },
    }
}
"""
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
"""
# Zalecane domyślne ID klucza głównego
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = 'accounts.User' # Tutaj używamy modelu z adresem e-mail

LOGIN_REDIRECT_URL = "tasks:list" 
LOGOUT_REDIRECT_URL = "accounts:login"
LOGIN_URL = "accounts:login"
# Email – konfiguracja bezpieczna
# Dev: konsola. Prod: SMTP z ENV
DEBUG = True
if DEBUG:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    # Email Configuration:
    EMAIL_HOST = 'smtp.gmail.com'
    EMAIL_HOST_USER = 'listtodo.pw@gmail.com'
    EMAIL_HOST_PASSWORD = 'USUNIETO'
    EMAIL_PORT = 587
    EMAIL_USE_TLS = True
else:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
    EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
    EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "true").lower() == "true"
    DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", EMAIL_HOST_USER)
# todo/settings.py
# Dodajemy typowe hosty deweloperskie, aby uniknąć DisallowedHost 
# Testujemy Continuous Deployment na Azure:
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "listtodo-fqhtd2f6drg2cpe7.francecentral-01.azurewebsites.net"]
STATIC_URL = "static/"
#STATICFILES_DIRS = [BASE_DIR / "static"]  # opcjonalnie, na dev 
ROOT_URLCONF = "todo.urls"
WSGI_APPLICATION = "todo.wsgi.application"
SECRET_KEY = "USUNIETO"
#Hopefully this fixes the problem
CSRF_TRUSTED_ORIGINS = ["https://listtodo-fqhtd2f6drg2cpe7.francecentral-01.azurewebsites.net"]

TIME_ZONE = "Europe/Warsaw"
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

