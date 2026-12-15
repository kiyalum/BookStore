from .base import *

DEBUG = True

INSTALLED_APPS += ["debug_toolbar"]

_locale_idx = MIDDLEWARE.index("django.middleware.locale.LocaleMiddleware")
MIDDLEWARE.insert(_locale_idx + 1, "debug_toolbar.middleware.DebugToolbarMiddleware")

ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1,web,0.0.0.0").split(",")
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CSRF_TRUSTED_ORIGINS", "http://localhost,http://127.0.0.1").split(",")
    if origin.strip()
]

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]

INTERNAL_IPS = ["127.0.0.1"]

if os.getenv("USE_SQLITE") == "1":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
