import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

# BASE
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")


def _csv_env(name):
    return [value.strip() for value in os.getenv(name, "").split(",") if value.strip()]

# ── Core ─────────────────────────────────────────────────────────
DEBUG = os.getenv("DJANGO_DEBUG", os.getenv("DEBUG", "False")).lower() == "true"
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-insecure-key"
    else:
        raise ImproperlyConfigured("SECRET_KEY must be set in production.")

# Hostnames and browser origins are deployment-specific, so production must provide them.
if DEBUG:
    ALLOWED_HOSTS = _csv_env("ALLOWED_HOSTS") or ["localhost", "127.0.0.1"]
else:
    ALLOWED_HOSTS = _csv_env("ALLOWED_HOSTS")
    if not ALLOWED_HOSTS:
        raise ImproperlyConfigured("ALLOWED_HOSTS must list the production backend hostname.")

CSRF_TRUSTED_ORIGINS = _csv_env("CSRF_TRUSTED_ORIGINS")
if DEBUG:
    CSRF_TRUSTED_ORIGINS = list(dict.fromkeys([
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        *CSRF_TRUSTED_ORIGINS,
    ]))

# ── Apps ─────────────────────────────────────────────────────────
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",

    # your apps
    "admin1.add_franchise.apps.AddFranchiseConfig",
    "admin1.accounts",
    "admin1.add_event",
    "admin1.profiles",
    "admin1.add_course",
    "Franchise.add_student",
    "admin1.add_staff",
    "admin1.notifications.apps.NotificationsConfig",
    "admin1.add_batch",
    "admin1.attendance",
]

# ── Middleware (order matters) ───────────────────────────────────
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",            # Must be high to handle preflight BEFORE CommonMiddleware
    "whitenoise.middleware.WhiteNoiseMiddleware",       # serve static files
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "admin1.accounts.middleware.RequireInitialPasswordChangeMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "backend_project.urls"
AUTH_USER_MODEL = "accounts.User"  # OK if app label is 'accounts'

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "backend_project.wsgi.application"

# ── Database (PostgreSQL in production; SQLite only for local development) ──
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

if not DATABASE_URL:
    if not DEBUG:
        raise ImproperlyConfigured(
            "DATABASE_URL must be configured in production with the PostgreSQL connection string."
        )
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    parsed_database_url = urlparse(DATABASE_URL)
    if parsed_database_url.scheme in ("postgres", "postgresql"):
        database_name = unquote(parsed_database_url.path.lstrip("/"))
        database_host = parsed_database_url.hostname or ""
        if not database_name or not database_host or not parsed_database_url.username:
            raise ImproperlyConfigured(
                "DATABASE_URL must include a database name, username, and host."
            )

        query_options = parse_qs(parsed_database_url.query)
        database_options = {
            key: values[-1] for key, values in query_options.items()
        }
        if database_host not in ("localhost", "127.0.0.1"):
            database_options.setdefault("sslmode", "require")

        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": database_name,
                "USER": unquote(parsed_database_url.username or ""),
                "PASSWORD": unquote(parsed_database_url.password or ""),
                "HOST": database_host,
                "PORT": str(parsed_database_url.port or 5432),
                "CONN_MAX_AGE": int(os.getenv("DB_CONN_MAX_AGE", "60")),
                "CONN_HEALTH_CHECKS": True,
                "OPTIONS": database_options,
            }
        }
    elif parsed_database_url.scheme == "sqlite" and DEBUG:
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": unquote(parsed_database_url.path.lstrip("/")),
            }
        }
    else:
        raise ImproperlyConfigured(
            "Production requires PostgreSQL. SQLite DATABASE_URL is allowed only when DEBUG=True."
        )

# ── Passwords ────────────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ── i18n ─────────────────────────────────────────────────────────
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ── Static / Media via WhiteNoise ────────────────────────────────
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", str(BASE_DIR / "media")))

# ── CORS ─────────────────────────────────────────────────────────
# Add exact origins (include https://) — frontend origin is critical and must match browser origin
CORS_ALLOWED_ORIGINS = _csv_env("CORS_ALLOWED_ORIGINS")
if DEBUG:
    CORS_ALLOWED_ORIGINS = list(dict.fromkeys([
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        *CORS_ALLOWED_ORIGINS,
    ]))
elif not CORS_ALLOWED_ORIGINS:
    raise ImproperlyConfigured("CORS_ALLOWED_ORIGINS must list the production frontend origin.")

if DEBUG:
    # Vite can advance to another port when its default is occupied.
    CORS_ALLOWED_ORIGIN_REGEXES = [
        r"^http://localhost:517\d+$",
        r"^http://127\.0\.0\.1:517\d+$",
    ]

# Allow credentials only if you actually use cookies; otherwise OK to leave True when using JWTs.
CORS_ALLOW_CREDENTIALS = True

# Common headers and methods used by browser requests and JWT authentication.
CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "accept-language",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
]

CORS_ALLOW_METHODS = [
    "DELETE",
    "GET",
    "OPTIONS",
    "PATCH",
    "POST",
    "PUT",
]

# ── DRF & JWT ───────────────────────────────────────────────────
from datetime import timedelta

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "10/minute",
        "login": "10/minute",
        "user": "120/minute",
        "password_reset": "5/hour",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# ── Optional SMTP email (Gmail App Password supplied by environment) ──
EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND",
    "django.core.mail.backends.smtp.EmailBackend",
)
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() == "true"
EMAIL_USE_SSL = os.getenv("EMAIL_USE_SSL", "False").lower() == "true"
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "30"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "shoratinnovations@gmail.com").strip()
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "").strip().replace(" ", "")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "shoratinnovations@gmail.com").strip()
if EMAIL_USE_TLS and EMAIL_USE_SSL:
    raise ImproperlyConfigured("EMAIL_USE_TLS and EMAIL_USE_SSL cannot both be enabled.")

# ── Security behind a TLS-terminating reverse proxy ───────────────
SERVER_EMAIL = os.getenv("SERVER_EMAIL", "shoratinnovations@gmail.com").strip()
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
PASSWORD_RESET_URL = os.getenv("PASSWORD_RESET_URL", f"{FRONTEND_URL}/reset-password")
PASSWORD_RESET_TIMEOUT = int(os.getenv("PASSWORD_RESET_TIMEOUT", "86400"))
if PASSWORD_RESET_TIMEOUT <= 0:
    raise ImproperlyConfigured("PASSWORD_RESET_TIMEOUT must be a positive number of seconds.")
SUPPORT_EMAIL = os.getenv("SUPPORT_EMAIL", "shoratinnovations@gmail.com").strip()

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "True").lower() == "true"
    SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"
