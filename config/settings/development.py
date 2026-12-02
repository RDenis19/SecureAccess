from os import environ

from environ import Env

from .base import *  # noqa: F403
from .base import BASE_DIR
from .environment import postgres_database, secret_key

dotenv = BASE_DIR / ".env"
if dotenv.is_file():
    Env.read_env(dotenv, overwrite=False)

DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
SECRET_KEY = secret_key(environ)
DATABASES = {"default": postgres_database(environ)}
