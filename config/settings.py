"""
Настройки проекта «Мастерская распила».

Все значения, которые различаются между компьютером разработчика и сервером,
читаются из переменных окружения или из файла .env в корне проекта
(см. .env.example). Для локального запуска достаточно скопировать
.env.example в .env — значения по умолчанию подходят для разработки.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Простейший загрузчик .env без внешних зависимостей."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv(BASE_DIR / ".env")


def env(key, default=None):
    return os.environ.get(key, default)


def env_bool(key, default=False):
    value = os.environ.get(key)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_list(key, default=""):
    return [item.strip() for item in os.environ.get(key, default).split(",") if item.strip()]


# --- Основное -------------------------------------------------------------

DEBUG = env_bool("DJANGO_DEBUG", True)

SECRET_KEY = env("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-insecure-key-change-me-in-production"
    else:
        raise RuntimeError("Задайте DJANGO_SECRET_KEY в .env для работы с DEBUG=False")

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")

# Полный адрес сайта — используется в Open Graph, canonical и sitemap.
SITE_URL = env("SITE_URL", "http://127.0.0.1:8000").rstrip("/")

INSTALLED_APPS = [
    # modeltranslation должен стоять до django.contrib.admin
    "modeltranslation",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    # Приложения проекта
    "main.apps.MainConfig",
    "services.apps.ServicesConfig",
    "portfolio.apps.PortfolioConfig",
    "orders.apps.OrdersConfig",
    "contacts.apps.ContactsConfig",
    "assistant.apps.AssistantConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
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
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "main.context_processors.site_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / env("SQLITE_NAME", "db.sqlite3"),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Язык и время ---------------------------------------------------------

LANGUAGE_CODE = "ru"
TIME_ZONE = env("DJANGO_TIME_ZONE", "Asia/Bishkek")
USE_I18N = True

# Языки сайта. Русский — основной (адреса без префикса: /uslugi/),
# кыргызский и английский открываются по адресам /ky/... и /en/...
LANGUAGES = [
    ("ru", "Русский"),
    ("ky", "Кыргызча"),
    ("en", "English"),
]
LOCALE_PATHS = [BASE_DIR / "locale"]

# Переводы текстов из админки (django-modeltranslation): у каждого текстового поля
# появляются версии для всех языков. Пустой перевод заменяется русским текстом.
MODELTRANSLATION_DEFAULT_LANGUAGE = "ru"
MODELTRANSLATION_FALLBACK_LANGUAGES = ("ru",)
USE_TZ = True

# --- Статика и медиа ------------------------------------------------------

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

# Публичные файлы (фотографии услуг, галереи, станка).
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
SERVE_MEDIA = env_bool("SERVE_MEDIA", False)

# Закрытые файлы — чертежи из заявок. Не раздаются публично,
# скачать их может только сотрудник через админку.
PRIVATE_MEDIA_ROOT = BASE_DIR / "private_media"

# Ограничения загрузки
ORDER_FILE_MAX_MB = int(env("ORDER_FILE_MAX_MB", "15"))
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Аналитика (необязательно) -------------------------------------------
# Счётчики подключаются, только если указаны номера. Цели: whatsapp, phone, order.
YANDEX_METRIKA_ID = env("YANDEX_METRIKA_ID", "")
GA_MEASUREMENT_ID = env("GA_MEASUREMENT_ID", "")

# --- Калькулятор раскроя и ИИ-консультант -------------------------------
# Консультант работает на Claude (Anthropic). Нужен ключ ANTHROPIC_API_KEY в .env;
# без него на сайте остаётся обычный калькулятор раскроя.
# Статическая версия сайта для GitHub Pages (manage.py export_static): без сервера —
# заявки уходят в WhatsApp, калькулятор считает в браузере, ИИ-консультант выключен.
STATIC_EXPORT = env_bool("STATIC_EXPORT", False)
ASSISTANT_ENABLED = env_bool("ASSISTANT_ENABLED", bool(env("ANTHROPIC_API_KEY")))
ASSISTANT_MODEL = env("ASSISTANT_MODEL", "claude-opus-5-5")
ASSISTANT_EFFORT = env("ASSISTANT_EFFORT", "low")                      # low | medium | high
ASSISTANT_RATE_LIMIT = int(env("ASSISTANT_RATE_LIMIT", "30"))          # сообщений с одного IP
ASSISTANT_RATE_WINDOW = int(env("ASSISTANT_RATE_WINDOW", "3600"))      # за N секунд
ASSISTANT_DAILY_LIMIT = int(env("ASSISTANT_DAILY_LIMIT", "500"))       # сообщений в сутки на весь сайт
CUTTING_KERF_MM = int(env("CUTTING_KERF_MM", "4"))                     # пропил пилы
CUTTING_TRIM_MM = int(env("CUTTING_TRIM_MM", "10"))                    # обрезка края листа

# --- Кэш (используется для ограничения частоты заявок) --------------------

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "raspil",
    }
}
ORDER_RATE_LIMIT = int(env("ORDER_RATE_LIMIT", "5"))          # заявок
ORDER_RATE_WINDOW = int(env("ORDER_RATE_WINDOW", "600"))      # за N секунд

# --- Почта: уведомления о новых заявках -----------------------------------

ORDER_NOTIFY_EMAILS = env_list("ORDER_NOTIFY_EMAILS", "")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "noreply@localhost")
if env("EMAIL_HOST"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = env("EMAIL_HOST")
    EMAIL_PORT = int(env("EMAIL_PORT", "587"))
    EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
    EMAIL_USE_SSL = env_bool("EMAIL_USE_SSL", False)
    EMAIL_TIMEOUT = 10
else:
    # Без настроек SMTP письма печатаются в консоль — удобно при разработке.
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# --- Безопасность для боевого сервера -------------------------------------

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(env("DJANGO_HSTS_SECONDS", "2592000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("DJANGO_HSTS_SUBDOMAINS", False)
    SECURE_HSTS_PRELOAD = False
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
    X_FRAME_OPTIONS = "DENY"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "orders": {"handlers": ["console"], "level": "INFO"},
    },
}
