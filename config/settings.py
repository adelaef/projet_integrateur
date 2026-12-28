"""Réglages du prototype « Portail Traiteur Géraldine ».

Toutes les valeurs sensibles viennent des variables d'environnement.
Sans variable, le prototype tourne en local avec SQLite et le connecteur Odoo simulé.
"""

import os
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-change-me-in-production")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o]
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])
    CSRF_TRUSTED_ORIGINS.append("https://" + os.environ["RENDER_EXTERNAL_HOSTNAME"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "portail",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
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
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "portail.context_processors.role",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=600
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "fr-be"
TIME_ZONE = "Europe/Brussels"
USE_I18N = True
USE_TZ = True
USE_THOUSAND_SEPARATOR = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage" if DEBUG
                    else "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Connecteur ERP : "mock" (simulé, par défaut) ou "odoo" (Odoo 18 réel en JSON-RPC).
# Connexion : chaque personne a un compte, son rôle vient de son groupe.
# PORTAIL_ROLE_LIBRE=1 remet le menu « Qui êtes-vous ? » (démo sans compte, tests).
PORTAIL_ROLE_LIBRE = os.environ.get("PORTAIL_ROLE_LIBRE") == "1"
# Mode démo : connexion en un clic à chaque compte fictif (tuiles + sélecteur de compte). Actif en local ;
# en ligne, PORTAIL_DEMO=1 pour la démo publique (données fictives), absent pour couper.
# Liens client et extra : valables jusqu'à ce nombre de jours après l'événement.
LIEN_VALIDITE_JOURS = int(os.environ.get("LIEN_VALIDITE_JOURS", "30"))
PORTAIL_DEMO = os.environ.get("PORTAIL_DEMO", "1" if DEBUG else "0") == "1"
LOGIN_URL = "portail:connexion"
LOGIN_REDIRECT_URL = "portail:accueil"
LOGOUT_REDIRECT_URL = "portail:connexion"

ERP_GATEWAY = os.environ.get("ERP_GATEWAY", "mock")
ODOO_URL = os.environ.get("ODOO_URL", "http://localhost:8069")
# Valeurs par défaut = l'Odoo de démo local (docker-compose.odoo.yml + setup_odoo), données fictives.
ODOO_DB = os.environ.get("ODOO_DB", "traiteur")
ODOO_USER = os.environ.get("ODOO_USER", "admin")
ODOO_API_KEY = os.environ.get("ODOO_API_KEY", "admin")
ODOO_DEMO_PASSWORD_PREFIX = os.environ.get("ODOO_DEMO_PASSWORD_PREFIX", "demo-")
ODOO_PUBLIC_URL = os.environ.get("ODOO_PUBLIC_URL", ODOO_URL)

# Adresse publique utilisée pour fabriquer les liens envoyés aux externes et aux clients.
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL") or (
    "https://" + os.environ["RENDER_EXTERNAL_HOSTNAME"] if os.environ.get("RENDER_EXTERNAL_HOSTNAME")
    else "http://localhost:8000")
