from pathlib import Path
import os, sys, socket
BASE_DIR = Path(__file__).resolve().parent.parent
RUN_ON_AZURE = ('--azure' in sys.argv) or (os.environ.get('USE_AZURE') == 'True')

if RUN_ON_AZURE:
    print("INFO: Running on Azure environment")
else:
    print("INFO: Running on local machine")
if RUN_ON_AZURE:
    sys.argv.remove('--azure') # Silly little trick to prevent Django from arguing about wrong argument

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
if RUN_ON_AZURE: # AZURE SQL DB - JK
    ALLOWED_HOSTS = [
        os.environ.get('WEBSITE_HOSTNAME'), 
        '.azurewebsites.net', 
        '169.254.131.4',
        'localhost',
        '127.0.0.1'
    ]
    AZURE_URL = f"https://{os.environ.get('WEBSITE_HOSTNAME')}"
    CSRF_TRUSTED_ORIGINS = ["https://*.azurewebsites.net", "http://localhost", "http://127.0.0.1"]
    DATABASES = {
        'default': {
            'ENGINE': 'mssql',
            'NAME': 'ListToDoDB',
            'HOST': 'listtodo.database.windows.net',
            'PORT': '1433',
            'OPTIONS': {
                'driver': 'ODBC Driver 18 for SQL Server',
                'extra_params': 'Authentication=ActiveDirectoryDefault;Encrypt=yes;TrustServerCertificate=no',
            },
        }
}
else:
    # Local Settings, SQLite3
    ALLOWED_HOSTS = ['localhost', '127.0.0.1']
    CSRF_TRUSTED_ORIGINS = [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:8080"
    ]
    DEBUG = True
    if getattr(sys, 'frozen', False):
        user_home = os.path.expanduser("~")
        db_path = os.path.join(os.path.dirname(sys.executable), 'db.sqlite3')
    else:
        db_path = os.path.join(BASE_DIR, 'db.sqlite3')

    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': db_path,
        }
    }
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
STATIC_URL = "static/"
#STATICFILES_DIRS = [BASE_DIR / "static"]  # opcjonalnie, na dev 
ROOT_URLCONF = "todo.urls"
WSGI_APPLICATION = "todo.wsgi.application"
SECRET_KEY = "USUNIETO"

TIME_ZONE = "Europe/Warsaw"
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

