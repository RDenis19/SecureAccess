from django.db.models import Exists, OuterRef

from apps.accounts.models import User


def manageable_accounts(actor):
    """Keep administrative accounts outside the ordinary-account management surface."""
    memberships = User.groups.through.objects.filter(user_id=OuterRef("pk"))
    direct_grants = User.user_permissions.through.objects.filter(user_id=OuterRef("pk"))
    return (
        User.objects.filter(is_staff=False, is_superuser=False)
        .exclude(pk=actor.pk)
        .filter(~Exists(memberships), ~Exists(direct_grants))
    )


def set_account_active(account, active):
    """The caller must hold an exclusive database row lock on this account."""
    if account.is_active == active:
        return
    account.is_active = active
    fields = ["is_active"]
    if not active:
        account.session_version += 1
        fields.append("session_version")
    account.save(update_fields=fields)
