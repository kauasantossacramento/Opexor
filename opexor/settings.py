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


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-inseguro-troque-em-producao-0p3x0r-c0mpr4s")
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")

# Endereço canônico usado no sitemap, nas tags canonical/Open Graph e nos dados estruturados.
# Ex.: https://www.opexor.com.br  (sem barra no final). Vazio = usa o domínio da requisição.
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

FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Quem entra direto por /painel/login/ volta para o painel (e não para /accounts/profile/).
LOGIN_URL = "/painel/login/"
LOGIN_REDIRECT_URL = "/painel/"

# E-mail: por padrão as mensagens só ficam no painel; configure SMTP para receber por e-mail.
EMAIL_BACKEND = os.environ.get("DJANGO_EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = os.environ.get("DJANGO_EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("DJANGO_EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("DJANGO_EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("DJANGO_EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("DJANGO_EMAIL_USE_TLS", True)
DEFAULT_FROM_EMAIL = os.environ.get("DJANGO_DEFAULT_FROM_EMAIL", "site@localhost")

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "2592000"))
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
}

# ---------------------------------------------------------------- Painel (Jazzmin)
JAZZMIN_SETTINGS = {
    "site_title": "Opexor",
    "site_header": "Opexor",
    "site_brand": "Painel Opexor",
    "site_logo": "img/simbolo-branco.svg",
    "login_logo": "img/logo-negativa.svg",
    "login_logo_dark": "img/logo.svg",
    "site_logo_classes": "",
    "site_icon": "img/favicon.png",
    "welcome_sign": "Painel administrativo do site Opexor",
    "copyright": "Opexor Comércio Atacadista LTDA",
    "search_model": ["core.Cotacao", "core.Produto"],
    "topmenu_links": [
        {"name": "Ver site", "url": "/", "new_window": True},
        {"name": "Cotações", "url": "/painel/core/cotacao/"},
        {"name": "Catálogo", "url": "/painel/core/produto/"},
        {"name": "Compras públicas", "url": "/painel/core/licitacao/"},
    ],
    "show_ui_builder": False,
    "custom_css": "css/painel.css",
    "order_with_respect_to": [
        "core.ConfiguracaoSite",
        "core.Secao",
        "core.Aviso",
        "core.Cotacao",
        "core.Linha",
        "core.Produto",
        "core.Licitacao",
        "core.PedidoAdesao",
        "core.Demanda",
        "core.CadastroFornecedor",
        "core.Conteudo",
        "core.Pergunta",
        "core.ImagemGaleria",
        "core.Documento",
        "core.MensagemContato",
        "core.Denuncia",
    ],
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.Group": "fas fa-users",
        "core.ConfiguracaoSite": "fas fa-sliders-h",
        "core.Secao": "fas fa-align-left",
        "core.Aviso": "fas fa-bullhorn",
        "core.Cotacao": "fas fa-file-invoice-dollar",
        "core.Linha": "fas fa-layer-group",
        "core.Produto": "fas fa-boxes",
        "core.Licitacao": "fas fa-landmark",
        "core.PedidoAdesao": "fas fa-file-signature",
        "core.Demanda": "fas fa-search-dollar",
        "core.CadastroFornecedor": "fas fa-truck-loading",
        "core.Conteudo": "fas fa-newspaper",
        "core.Pergunta": "fas fa-question-circle",
        "core.ImagemGaleria": "fas fa-photo-video",
        "core.Documento": "fas fa-file-contract",
        "core.MensagemContato": "fas fa-envelope",
        "core.Denuncia": "fas fa-shield-alt",
    },
    "changeform_format": "horizontal_tabs",
}
JAZZMIN_UI_TWEAKS = {
    "navbar": "navbar-white navbar-light",
    "sidebar": "sidebar-dark-primary",
    "brand_colour": "navbar-primary",
    "accent": "accent-info",
    "button_classes": {"primary": "btn-primary", "success": "btn-success"},
}
