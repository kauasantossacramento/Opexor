"""Configurações do projeto Opexor.

Valores sensíveis vêm de variáveis de ambiente (veja .env.example).
"""
import os
from pathlib import Path

from ._env import carregar

BASE_DIR = Path(__file__).resolve().parent.parent
carregar(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes", "on")


def env_list(name, default=""):
    return [v.strip() for v in os.environ.get(name, default).split(",") if v.strip()]


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-inseguro-troque-em-producao-opx-7c41d2")
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0,testserver")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")

# Endereço público usado em links canônicos, sitemap e dados estruturados.
SITE_URL = os.environ.get("DJANGO_SITE_URL", "").rstrip("/")

INSTALLED_APPS = [
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "django.contrib.sitemaps",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "opexor.urls"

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
                "core.context_processors.site",
            ],
        },
    },
]

WSGI_APPLICATION = "opexor.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("DJANGO_DB_PATH", BASE_DIR / "db.sqlite3"),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Bahia"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
        if not DEBUG
        else "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
# Anexos privados (currículos, planilhas de cotação, catálogos): nunca servidos publicamente.
PRIVATE_ROOT = Path(os.environ.get("DJANGO_PRIVATE_ROOT", BASE_DIR / "privado"))

FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 15 * 1024 * 1024

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# E-mail: por padrão os formulários só ficam no painel; configure SMTP para receber por e-mail.
EMAIL_BACKEND = os.environ.get("DJANGO_EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = os.environ.get("DJANGO_EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("DJANGO_EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("DJANGO_EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("DJANGO_EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("DJANGO_EMAIL_USE_TLS", True)
DEFAULT_FROM_EMAIL = os.environ.get("DJANGO_DEFAULT_FROM_EMAIL", "site@opexor.com.br")

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
    SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "0"))
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SSL_REDIRECT", False)

# ---------------------------------------------------------------- Painel (Jazzmin)
JAZZMIN_SETTINGS = {
    "site_title": "Opexor",
    "site_header": "Opexor",
    "site_brand": "Painel Opexor",
    "site_logo": "img/simbolo.svg",
    "login_logo": "img/logo.svg",
    "login_logo_dark": "img/logo-branca.svg",
    "site_logo_classes": "",
    "site_icon": "img/favicon-32.png",
    "welcome_sign": "Painel administrativo do site · Feito com ♡ por KS Tec",
    "copyright": "Opexor · Feito com ♡ por KS Tec",
    "search_model": ["core.Cotacao", "core.Fornecedor"],
    "topmenu_links": [
        {"name": "Ver site", "url": "/", "new_window": True},
        {"name": "Cotações", "url": "admin:core_cotacao_changelist"},
    ],
    "show_ui_builder": False,
    "order_with_respect_to": [
        "core.ConfiguracaoSite", "core.Secao", "core.Aviso",
        "core.Cotacao", "core.Fornecedor", "core.MensagemContato",
        "core.Solucao", "core.Etapa", "core.Diferencial", "core.Segmento", "core.Numero",
        "core.Documento", "core.Noticia", "core.Vaga", "core.Candidatura", "core.Denuncia",
    ],
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.Group": "fas fa-users",
        "core.ConfiguracaoSite": "fas fa-sliders-h",
        "core.Secao": "fas fa-align-left",
        "core.Aviso": "fas fa-bullhorn",
        "core.Cotacao": "fas fa-file-invoice-dollar",
        "core.Fornecedor": "fas fa-truck-loading",
        "core.Solucao": "fas fa-boxes",
        "core.Etapa": "fas fa-project-diagram",
        "core.Diferencial": "fas fa-star",
        "core.Segmento": "fas fa-building",
        "core.Numero": "fas fa-chart-line",
        "core.Documento": "fas fa-file-contract",
        "core.Noticia": "fas fa-newspaper",
        "core.Vaga": "fas fa-briefcase",
        "core.Candidatura": "fas fa-id-badge",
        "core.MensagemContato": "fas fa-envelope",
        "core.Denuncia": "fas fa-shield-alt",
    },
    "changeform_format": "horizontal_tabs",
    "custom_css": "css/painel.css",
}
JAZZMIN_UI_TWEAKS = {
    "navbar": "navbar-dark",
    "sidebar": "sidebar-dark-info",
    "brand_colour": "navbar-dark",
    "accent": "accent-info",
    "button_classes": {"primary": "btn-primary", "success": "btn-success"},
}
