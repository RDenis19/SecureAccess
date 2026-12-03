from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.crypto import salted_hmac


class User(AbstractUser):
    """User identity for SecureAccess, with Django's authentication fields."""

    session_version = models.PositiveIntegerField(default=0, editable=False)

    class Meta(AbstractUser.Meta):
        permissions = [("assign_access_role", "Puede asignar roles de SecureAccess")]

    def _get_session_auth_hash(self, secret=None):
        original = super()._get_session_auth_hash(secret=secret)
        if not self.session_version:
            return original
        return salted_hmac(
            "apps.accounts.User.session_version",
            f"{original}:{self.session_version}",
            secret=secret,
            algorithm="sha256",
        ).hexdigest()
