import logging

from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.db import DatabaseError, transaction
from django.dispatch import receiver

from apps.accounts.security import client_ip_address

from .models import EventKind
from .services import record_event

logger = logging.getLogger(__name__)


def socket_address(request):
    address = client_ip_address(request) if request is not None else None
    # PostgreSQL INET stores an address without an interface scope.
    return address if address and "%" not in address else None


def record_login_event(kind: EventKind, request, *, actor_id=None):
    try:
        # Isolate audit write failures so they do not taint the authentication transaction.
        with transaction.atomic():
            record_event(kind, actor_id=actor_id, address=socket_address(request))
    except DatabaseError:
        logger.warning("No se pudo registrar el evento de autenticación (%s).", kind)


@receiver(user_logged_in, dispatch_uid="audit.successful_login")
def successful_login(sender, request, user, **kwargs):
    record_login_event(EventKind.LOGIN_SUCCEEDED, request, actor_id=user.pk)


@receiver(user_login_failed, dispatch_uid="audit.failed_login")
def failed_login(sender, request, **kwargs):
    # The signal can provide credentials. Ignore them entirely, including the submitted username.
    record_login_event(EventKind.LOGIN_FAILED, request)
