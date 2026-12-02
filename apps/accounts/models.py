from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """User identity for SecureAccess, with Django's authentication fields."""
