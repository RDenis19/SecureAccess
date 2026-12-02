from os import environ
from secrets import token_urlsafe

from .base import *  # noqa: F403
from .environment import postgres_database

SECRET_KEY = token_urlsafe(48)
ALLOWED_HOSTS = ["testserver"]
DATABASES = {"default": postgres_database(environ, testing=True)}
