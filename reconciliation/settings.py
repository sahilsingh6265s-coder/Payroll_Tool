import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
# Separate local key for each installation, shared across server restarts.
key_path = BASE_DIR / ".local-secret"
if not key_path.exists():
    try:
        with key_path.open("x") as f:
            f.write(secrets.token_urlsafe(48))
        key_path.chmod(0o600)
    except FileExistsError:
        pass
SECRET_KEY = key_path.read_text()
DEBUG = False
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
ROOT_URLCONF = "urls"
INSTALLED_APPS = ["django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions", "ledger"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware", "django.contrib.sessions.middleware.SessionMiddleware",
              "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
              "django.contrib.auth.middleware.AuthenticationMiddleware"]
TEMPLATES = [{"BACKEND":"django.template.backends.django.DjangoTemplates","APP_DIRS":True,
              "OPTIONS":{"context_processors":["django.template.context_processors.request"]}}]
DATABASES = {"default":{"ENGINE":"django.db.backends.sqlite3","NAME":BASE_DIR / "demo.sqlite3",
                        "OPTIONS":{"transaction_mode":"IMMEDIATE"}}}
if os.getenv("PGDATABASE"):
    DATABASES["default"] = {"ENGINE":"django.db.backends.postgresql", "NAME":os.environ["PGDATABASE"],
        "USER":os.getenv("PGUSER",""), "PASSWORD":os.getenv("PGPASSWORD",""), "HOST":os.getenv("PGHOST","localhost"),
        "PORT":os.getenv("PGPORT","5432")}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = False
TIME_ZONE = "Asia/Kolkata"
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/login/"
