from django.contrib.auth.models import Group

from apps.access_control.services import COMMON, ROLE_NAMES, role_accounts


def manageable_accounts(actor):
    """Keep administrative accounts outside the ordinary-account management surface."""
    common = Group.objects.filter(name=ROLE_NAMES[COMMON], permissions__isnull=True).values("pk")
    return role_accounts(actor.pk, common)


def set_account_active(account, active):
    """The caller must hold an exclusive database row lock on this account."""
    if account.is_active == active:
        return False
    account.is_active = active
    fields = ["is_active"]
    if not active:
        account.session_version += 1
        fields.append("session_version")
    account.save(update_fields=fields)
    return True
