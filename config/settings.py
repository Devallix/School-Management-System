"""
EBSMS project settings.

A single settings module shared by every environment. The active environment
is selected with the ``DJANGO_ENV`` variable (default: ``development``):

  - development: DEBUG on, SQLite, debug toolbar, console email
  - production:  DEBUG off, PostgreSQL, security hardening, SMTP email

Secret values must never be hardcoded here; they are read from the ``.env``
file at the project root via python-dotenv.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env at the project root.
load_dotenv(BASE_DIR / ".env")


def env(key: str, default: str = "") -> str:
    """Read an environment variable, falling back to a default value."""
    return os.environ.get(key, default)


# Active deployment environment: development | production
ENVIRONMENT = env("DJANGO_ENV", "development").lower()
IS_PRODUCTION = ENVIRONMENT == "production"

# ---------------------------------------------------------------------------
# Core Django settings
# ---------------------------------------------------------------------------

SECRET_KEY = env("SECRET_KEY", "django-insecure-ebsms-change-me")

ALLOWED_HOSTS = [host.strip() for host in env("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if host.strip()]

# ---------------------------------------------------------------------------
# Application definition
# ---------------------------------------------------------------------------

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "crispy_forms",
    "crispy_bootstrap5",
    "django_filters",
    "widget_tweaks",
]

LOCAL_APPS = [
    "core",
    "accounts",
    "dashboard",
    "academics",
    "students",
    "teachers",
    "teacher_workspace",
    "attendance",
    "results",
    "promotions",
    "finance",
    "library",
    "analytics",
    "reports",
    "settings_app",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "accounts.middleware.AccountStatusMiddleware",
    "settings_app.middleware.MaintenanceModeMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.notifications",
                "settings_app.context_processors.school_profile",
                "settings_app.context_processors.login_slideshow",
                "settings_app.context_processors.user_preferences",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# ---------------------------------------------------------------------------
# Password validation
# ---------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

AUTH_USER_MODEL = "accounts.CustomUser"

# Replaces the default ModelBackend so permissions granted through a user's
# dynamic Role are honoured by has_perm() and the perms template variable.
AUTHENTICATION_BACKENDS = ["accounts.backends.RoleBackend"]

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard:index"
LOGOUT_REDIRECT_URL = "accounts:login"

# ---------------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------------

LANGUAGE_CODE = "en-us"

TIME_ZONE = "Africa/Accra"

USE_I18N = True

USE_TZ = True

# ---------------------------------------------------------------------------
# Static files (CSS, JavaScript, Images)
# ---------------------------------------------------------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# ---------------------------------------------------------------------------
# Media files
# ---------------------------------------------------------------------------

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# ---------------------------------------------------------------------------
# Crispy Forms
# ---------------------------------------------------------------------------

CRISPY_ALLOWED_TEMPLATE_PACKS = ["bootstrap5"]
CRISPY_TEMPLATE_PACK = "bootstrap5"

# ---------------------------------------------------------------------------
# Default primary key field type
# ---------------------------------------------------------------------------

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Environment-specific overrides
# ---------------------------------------------------------------------------

if IS_PRODUCTION:
    DEBUG = False

    (BASE_DIR / "logs").mkdir(parents=True, exist_ok=True)

    SECRET_KEY = env("SECRET_KEY")
    if not SECRET_KEY or SECRET_KEY.startswith("django-insecure-ebsms-change-me"):
        raise RuntimeError("SECRET_KEY must be set to a strong value in production.")

    ALLOWED_HOSTS = [host.strip() for host in env("ALLOWED_HOSTS", "").split(",") if host.strip()]
    if not ALLOWED_HOSTS:
        raise RuntimeError("ALLOWED_HOSTS must be configured in production.")

    # PostgreSQL database from environment variables.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("DATABASE_NAME", "ebenezer_sms"),
            "USER": env("DATABASE_USER", "ebenezer"),
            "PASSWORD": env("DATABASE_PASSWORD", ""),
            "HOST": env("DATABASE_HOST", "127.0.0.1"),
            "PORT": env("DATABASE_PORT", "5432"),
        }
    }

    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }

    # Security hardening
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True

    X_FRAME_OPTIONS = "DENY"

    CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in env("CSRF_TRUSTED_ORIGINS", "").split(",") if origin.strip()]

    # Email
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = env("EMAIL_HOST", "")
    EMAIL_PORT = int(env("EMAIL_PORT", "587"))
    EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = env("EMAIL_USE_TLS", "false").lower() == "true"
    EMAIL_USE_SSL = env("EMAIL_USE_SSL", "false").lower() == "true"
    DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "Ebenezer Educational Centre <no-reply@ebenezer.edu.gh>")

    # Logging
    LOGGING = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "verbose": {"format": "{levelname} {asctime} {module} {message}", "style": "{"},
        },
        "handlers": {
            "file": {
                "level": "ERROR",
                "class": "logging.handlers.RotatingFileHandler",
                "filename": BASE_DIR / "logs" / "ebsms.log",
                "maxBytes": 5 * 1024 * 1024,
                "backupCount": 5,
                "formatter": "verbose",
            },
            "console": {
                "level": "WARNING",
                "class": "logging.StreamHandler",
                "formatter": "verbose",
            },
        },
        "root": {
            "handlers": ["file", "console"],
            "level": "WARNING",
        },
    }
else:
    DEBUG = env("DEBUG", "true").lower() == "true"

    ALLOWED_HOSTS = ["*"]

    # The Django Debug Toolbar only makes sense while actually debugging;
    # it is installed and wired up solely when DEBUG is on. Deployments that
    # run development-mode settings with DEBUG off (e.g. PythonAnywhere with
    # SQLite) therefore do not need the package installed.
    if DEBUG:
        INSTALLED_APPS += ["debug_toolbar"]  # noqa: F811

        MIDDLEWARE = [
            "debug_toolbar.middleware.DebugToolbarMiddleware",
        ] + MIDDLEWARE  # noqa: F811

        INTERNAL_IPS = [
            "127.0.0.1",
        ]

    # Email: use the real SMTP provider when credentials are configured,
    # otherwise fall back to the console backend (prints to the terminal).
    if env("EMAIL_HOST"):
        EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
        EMAIL_HOST = env("EMAIL_HOST")
        EMAIL_PORT = int(env("EMAIL_PORT", "587"))
        EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
        EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
        EMAIL_USE_TLS = env("EMAIL_USE_TLS", "false").lower() == "true"
        EMAIL_USE_SSL = env("EMAIL_USE_SSL", "false").lower() == "true"
    else:
        EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "Ebenezer Educational Centre <no-reply@ebenezer.edu.gh>")
