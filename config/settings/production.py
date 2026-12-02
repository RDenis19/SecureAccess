from os import environ

from .base import *  # noqa: F403
from .environment import postgres_database, production_hosts, secret_key

SECRET_KEY = secret_key(environ)
ALLOWED_HOSTS = production_hosts(environ)
DATABASES = {"default": postgres_database(environ)}

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
