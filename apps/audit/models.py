from django.conf import settings
from django.db import models


class EventKind(models.TextChoices):
    LOGIN_SUCCEEDED = "login_succeeded", "Inicio de sesión correcto"
    LOGIN_FAILED = "login_failed", "Inicio de sesión fallido"
    PASSWORD_CHANGED = "password_changed", "Contraseña actualizada"
    USER_CREATED = "user_created", "Cuenta creada"
    USER_UPDATED = "user_updated", "Cuenta editada"
    USER_ACTIVATED = "user_activated", "Cuenta activada"
    USER_DEACTIVATED = "user_deactivated", "Cuenta desactivada"
    ADMIN_GRANTED = "admin_granted", "Rol Administrador asignado"
    ADMIN_REVOKED = "admin_revoked", "Rol Administrador retirado"


class AuditEvent(models.Model):
    kind = models.CharField(max_length=24, choices=EventKind, editable=False)
    occurred_at = models.DateTimeField(auto_now_add=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+", editable=False
    )
    subject = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+", editable=False
    )
    address = models.GenericIPAddressField(null=True, editable=False)

    class Meta:
        default_permissions = ("view",)
        ordering = ("-occurred_at", "-pk")
        verbose_name = "evento de auditoría"
        verbose_name_plural = "eventos de auditoría"
        indexes = [
            models.Index(fields=["-occurred_at", "-id"], name="audit_recent"),
            models.Index(fields=["kind", "-occurred_at", "-id"], name="audit_kind_recent"),
        ]
        constraints = [
            models.CheckConstraint(condition=models.Q(kind__in=EventKind.values), name="audit_kind_known"),
        ]
