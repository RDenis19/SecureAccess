from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from apps.accounts.security import client_ip_address

from .models import EventKind
from .services import record_event


def socket_address(request):
    address = client_ip_address(request) if request is not None else None
    # PostgreSQL INET stores an address without an interface scope.
    return address if address and "%" not in address else None


@receiver(user_logged_in, dispatch_uid="audit.successful_login")
def successful_login(sender, request, user, **kwargs):
    record_event(EventKind.LOGIN_SUCCEEDED, actor_id=user.pk, address=socket_address(request))


@receiver(user_login_failed, dispatch_uid="audit.failed_login")
def failed_login(sender, request, **kwargs):
    # The signal can provide credentials. Ignore them entirely, including the submitted username.
    record_event(EventKind.LOGIN_FAILED, address=socket_address(request))
