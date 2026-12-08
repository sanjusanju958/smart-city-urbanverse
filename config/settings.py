"""
Django settings for UrbanVerse project.

UrbanVerse – Generative AI–Powered Smart City Planning Platform.
Phase 1: Project Foundation & Security Hardening.
Phase 2: Authentication, Role-Based Access Control, and User Management.
"""

from pathlib import Path
import os
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file (override ambient system variables like DEBUG)
load_dotenv(BASE_DIR / ".env", override=True)


# ==============================================================================
# ENVIRONMENT VALIDATION & CORE SECURITY
# ==============================================================================
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    # Deterministic fallback development key for zero-friction local installation
    SECRET_KEY = "django-insecure-urbanverse-smart-city-dev-fallback-key-2026-safe"

DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1", "t", "yes")

ALLOWED_HOSTS_RAW = os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost,testserver,*")
ALLOWED_HOSTS = [host.strip() for host in ALLOWED_HOSTS_RAW.split(",") if host.strip()]


# ==============================================================================
# APPLICATION DEFINITION (MODULAR MONOLITH)
# ==============================================================================
INSTALLED_APPS = [
    # Django Built-in Apps
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # UrbanVerse Platform Apps
    "accounts.apps.AccountsConfig",
    "core.apps.CoreConfig",
    "planning.apps.PlanningConfig",
    "datahub.apps.DatahubConfig",
    "analytics.apps.AnalyticsConfig",
    "ai_engine.apps.AiEngineConfig",
    "reports.apps.ReportsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.navigation_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# ==============================================================================
# DATABASE CONFIGURATION (Intelligent Auto-Detect: Zero-Setup SQLite / MySQL 8.0)
# ==============================================================================
DB_ENGINE = os.getenv("DB_ENGINE", "").lower()
has_mysql_config = bool(
    os.getenv("DB_NAME") and os.getenv("DB_USER") and os.getenv("DB_PASSWORD") is not None
)

use_mysql = (DB_ENGINE == "mysql") or (DB_ENGINE != "sqlite" and has_mysql_config)

if use_mysql:
    DB_NAME = os.getenv("DB_NAME", "urbanverse_db")
    DB_USER = os.getenv("DB_USER", "urbanverse_user")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = os.getenv("DB_PORT", "3306")

    TEST_DB_USER = os.getenv("TEST_DB_USER")
    TEST_DB_PASSWORD = os.getenv("TEST_DB_PASSWORD")

    import sys
    is_running_tests = "test" in sys.argv

    effective_db_user = TEST_DB_USER if (is_running_tests and TEST_DB_USER) else DB_USER
    effective_db_password = TEST_DB_PASSWORD if (is_running_tests and TEST_DB_PASSWORD) else DB_PASSWORD

    if is_running_tests:
        # Use fast hasher exclusively during automated test runs for optimal speed
        PASSWORD_HASHERS = [
            "django.contrib.auth.hashers.MD5PasswordHasher",
        ]

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": DB_NAME,
            "USER": effective_db_user,
            "PASSWORD": effective_db_password,
            "HOST": DB_HOST,
            "PORT": DB_PORT,
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": (
                    "SET sql_mode='STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION', "
                    "default_storage_engine=INNODB"
                ),
            },
            "TEST": {
                "NAME": "test_urbanverse_db",
                "CHARSET": "utf8mb4",
                "COLLATION": "utf8mb4_unicode_ci",
            },
        }
    }
else:
    # Zero-configuration SQLite database (Pre-seeded with smart city data)
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


# ==============================================================================
# AUTHENTICATION & CUSTOM USER MODEL
# ==============================================================================
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Authentication URLs
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:role_redirect"
LOGOUT_REDIRECT_URL = "accounts:login"


# ==============================================================================
# SESSION & COOKIE SECURITY MANAGEMENT
# ==============================================================================
# Default session age is 24 hours; extended dynamically when 'Remember Me' is selected
SESSION_COOKIE_AGE = 86400
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG

CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = not DEBUG

# Security Headers (Production-ready)
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"


# ==============================================================================
# EMAIL MANAGEMENT (DEVELOPMENT & PRODUCTION READY)
# ==============================================================================
EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "no-reply@urbanverse.local")


# ==============================================================================
# INTERNATIONALIZATION & LOCALIZATION
# ==============================================================================
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True


# ==============================================================================
# STATIC & MEDIA FILES
# ==============================================================================
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"


# ==============================================================================
# DEFAULT PRIMARY KEY FIELD TYPE
# ==============================================================================
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ==============================================================================
# AI PROVIDER CONFIGURATION (GROQ GENERATIVE AI PIPELINE - PHASE 8 & 9)
# ==============================================================================
AI_PROVIDER = os.getenv("AI_PROVIDER", "groq")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_TIMEOUT_SECONDS = int(os.getenv("GROQ_TIMEOUT_SECONDS", "30"))
GROQ_MAX_RETRIES = int(os.getenv("GROQ_MAX_RETRIES", "2"))
