"""
Django settings for the Integrated Polar Expedition Logistics and Asset
Management System.

Unit I of the syllabus: project creation, project structure and settings.
Every setting below is plain Django - no third party packages are required.
"""

from pathlib import Path

# BASE_DIR points at the folder that contains manage.py.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: replace this value with a real secret in production.
SECRET_KEY = 'django-insecure-u4z*-iec(ffo6(4z++s)t#2u3w@)uyh43m+h)r!h34lxtfl0#+'

# Unit III: DEBUG is useful while debugging; turn it off in production.
DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '[::1]', 'testserver']

# Unit I: projects and apps. The project owns configuration, the app owns
# models, views, templates and URLs for the expedition domain.
INSTALLED_APPS = [
    'django.contrib.admin',          # Unit V - Django Admin
    'django.contrib.auth',           # Unit VI - users and authentication
    'django.contrib.contenttypes',
    'django.contrib.sessions',       # Unit VI - sessions
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'expedition',                    # our own app (Unit I)
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',   # Unit IV - CSRF protection
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
]

ROOT_URLCONF = 'polar_expedition.urls'

# Unit III: template engine. APP_DIRS lets Django find
# expedition/templates/... automatically.
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'expedition.context_processors.site_settings',
            ],
        },
    },
]

WSGI_APPLICATION = 'polar_expedition.wsgi.application'
ASGI_APPLICATION = 'polar_expedition.asgi.application'

# Unit V: database configuration.
# SQLite is used because it ships with Python and needs no separate server.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
# For PostgreSQL the same project only needs this block changed, e.g.:
# 'ENGINE': 'django.db.backends.postgresql',
# 'NAME': 'polar_logistics', 'USER': 'polar', 'PASSWORD': '...',
# 'HOST': 'localhost', 'PORT': '5432',

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Unit VI: authentication URLs and session lifetime.
LOGIN_URL = 'expedition:login'
LOGIN_REDIRECT_URL = 'expedition:dashboard'
LOGOUT_REDIRECT_URL = 'expedition:home'
SESSION_COOKIE_AGE = 60 * 60 * 8     # 8 hours
SESSION_SAVE_EVERY_REQUEST = True    # keeps the "last activity" fresh

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Unit III: debugging. Log messages to the console so `runserver` shows
# useful information while keeping templates free of raw exceptions.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'simple': {'format': '%(levelname)s %(name)s: %(message)s'},
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'simple'},
    },
    'loggers': {
        'django.request': {'handlers': ['console'], 'level': 'ERROR', 'propagate': False},
        'expedition': {'handlers': ['console'], 'level': 'DEBUG', 'propagate': False},
    },
}


STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}


import os

SECRET_KEY = os.environ.get("SECRET_KEY", "123456")
DEBUG = os.environ.get("DEBUG", "False") == "True"

ALLOWED_HOSTS = os.environ.get(
    "ALLOWED_HOSTS",
    "localhost,127.0.0.1"
).split(",")