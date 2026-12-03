from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.shortcuts import get_object_or_404

from apps.accounts.models import User
from apps.audit.models import EventKind
from apps.audit.services import VIEW_AUDIT_GRANT, record_event

ADMIN = "admin"
COMMON = "common"
ROLE_NAMES = {ADMIN: "Administrador", COMMON: "Usuario común"}
ASSIGN_ROLE = "accounts.assign_access_role"
ROLE_MANAGER_PERMISSIONS = ("accounts.view_user", ASSIGN_ROLE)
ADMIN_PERMISSIONS = frozenset(
    {
        ("accounts", "user", "view_user"),
        ("accounts", "user", "add_user"),
        ("accounts", "user", "change_user"),
        ("accounts", "user", "assign_access_role"),
        VIEW_AUDIT_GRANT,
    }
)


def role_accounts(actor_id, allowed_groups):
    memberships = User.groups.through.objects.filter(user_id=OuterRef("pk"))
    foreign_groups = memberships.exclude(group_id__in=allowed_groups)
    direct = User.user_permissions.through.objects.filter(user_id=OuterRef("pk"))
    return (
        User.objects.filter(is_staff=False, is_superuser=False)
        .exclude(pk=actor_id)
        .filter(~Exists(foreign_groups), ~Exists(direct))
    )


def configured_groups(*, lock=False):
    groups = Group.objects.filter(name__in=ROLE_NAMES.values()).order_by("pk")
    if lock:
        groups = groups.select_for_update()
    by_name = {group.name: group for group in groups}
    result = {}
    for role, name in ROLE_NAMES.items():
        group = by_name.get(name)
        expected = ADMIN_PERMISSIONS if role == ADMIN else frozenset()
        actual = group and set(
            group.permissions.values_list("content_type__app_label", "content_type__model", "codename")
        )
        if group is None or actual != expected:
            raise PermissionDenied("La configuración de roles requiere revisión local.")
        result[role] = group
    return result


def require_role_manager(actor, groups):
    expected = list(actor.groups.values_list("pk", flat=True))
    if (
        not actor.is_active
        or actor.is_staff
        or actor.is_superuser
        or expected != [groups[ADMIN].pk]
        or actor.user_permissions.exists()
        or not actor.has_perms(ROLE_MANAGER_PERMISSIONS)
    ):
        raise PermissionDenied


def assignment_accounts(actor_id, groups):
    memberships = User.groups.through.objects.filter(user_id=OuterRef("pk"))
    return (
        role_accounts(actor_id, [group.pk for group in groups.values()])
        .filter(is_active=True)
        .annotate(
            administrator=Exists(memberships.filter(group_id=groups[ADMIN].pk)),
            explicit_common=Exists(memberships.filter(group_id=groups[COMMON].pk)),
        )
        .exclude(administrator=True, explicit_common=True)
    )


def set_role(account, group):
    if set(account.groups.values_list("pk", flat=True)) == {group.pk}:
        return False
    account.groups.set([group])
    account.session_version += 1
    account.save(update_fields=["session_version"])
    return True


@transaction.atomic
def change_role(actor, account_id, role):
    if role not in ROLE_NAMES:
        raise PermissionDenied
    groups = configured_groups(lock=True)
    # Lock out concurrent role changes, then evaluate authorization from fresh rows.
    locked = User.objects.select_for_update().filter(pk__in=(actor.pk, account_id)).order_by("pk")
    accounts = {account.pk: account for account in locked}
    current = accounts.get(actor.pk)
    if not current or current.session_version != actor.session_version:
        raise PermissionDenied
    require_role_manager(current, groups)
    target = get_object_or_404(assignment_accounts(current.pk, groups), pk=account_id)
    if role == COMMON and not target.administrator:
        return False
    changed = set_role(target, groups[role])
    if changed:
        kind = EventKind.ADMIN_GRANTED if role == ADMIN else EventKind.ADMIN_REVOKED
        record_event(kind, actor_id=current.pk, subject_id=target.pk)
    return changed


@transaction.atomic
def provision_first_admin(username):
    admin, was_created = Group.objects.get_or_create(name=ROLE_NAMES[ADMIN])
    if was_created:
        wanted = Q()
        for app_label, model, codename in ADMIN_PERMISSIONS:
            wanted |= Q(content_type__app_label=app_label, content_type__model=model, codename=codename)
        admin.permissions.set(Permission.objects.filter(wanted))
    Group.objects.get_or_create(name=ROLE_NAMES[COMMON])
    groups = configured_groups(lock=True)
    admin = groups[ADMIN]
    target = User.objects.select_for_update().filter(username=username).first()
    if (
        not target
        or not target.has_usable_password()
        or not assignment_accounts(None, groups).filter(pk=target.pk).exists()
    ):
        raise PermissionDenied("Elige una cuenta habitual, activa y con contraseña.")
    if target.groups.filter(pk=admin.pk).exists():
        return False
    if User.objects.filter(groups=admin).exists():
        raise PermissionDenied("Ya existe un Administrador. Gestiona los roles desde la aplicación.")
    changed = set_role(target, admin)
    if changed:
        record_event(EventKind.ADMIN_GRANTED, subject_id=target.pk)
    return changed
