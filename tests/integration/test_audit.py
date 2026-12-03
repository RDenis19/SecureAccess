from importlib import import_module
from io import StringIO
from secrets import token_urlsafe
from types import SimpleNamespace

import pytest
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.db import DatabaseError, connection
from django.db.migrations.loader import MigrationLoader
from django.test import RequestFactory
from django.urls import reverse

from apps.access_control import services as roles
from apps.accounts import views as accounts
from apps.audit import signals
from apps.audit.models import AuditEvent, EventKind
from apps.audit.views import history
from apps.users import views as users

from .postgres import postgres_markers

pytestmark = postgres_markers()
BACKEND = "django.contrib.auth.backends.ModelBackend"
OLD_CODENAMES = ("view_user", "add_user", "change_user", "assign_access_role")


@pytest.fixture
def people(django_user_model):
    admin = django_user_model.objects.create_user(username="gestora", password=token_urlsafe(24))
    ordinary = django_user_model.objects.create_user(username="cuenta_habitual", password=token_urlsafe(24))
    call_command("preparar_roles", administrador=admin.username, stdout=StringIO())
    admin.refresh_from_db()
    return admin, ordinary


def test_authentication_audit_uses_only_known_account_and_socket_peer(client, django_user_model):
    password = token_urlsafe(24)
    other = token_urlsafe(24)
    password_new = token_urlsafe(24)
    untrusted_name = token_urlsafe(18)
    user = django_user_model.objects.create_user(username="autenticacion_auditada", password=password)
    login = reverse("accounts:login")
    peer = "192.0.2.81"
    header_address = "198.51.100.50"
    assert (
        client.post(
            login,
            {"username": untrusted_name, "password": other},
            REMOTE_ADDR=peer,
            HTTP_X_FORWARDED_FOR=header_address,
        ).status_code
        == 200
    )
    assert (
        client.post(login, {"username": user.username, "password": password}, REMOTE_ADDR=peer).status_code
        == 302
    )
    private_session = client.session.session_key
    response = client.post(
        reverse("accounts:password_change"),
        {"old_password": password, "new_password1": password_new, "new_password2": password_new},
    )
    assert response.status_code == 302
    events = list(AuditEvent.objects.order_by("pk").values())
    assert [(e["kind"], e["actor_id"], e["subject_id"], e["address"]) for e in events] == [
        (EventKind.LOGIN_FAILED, None, None, peer),
        (EventKind.LOGIN_SUCCEEDED, user.pk, None, peer),
        (EventKind.PASSWORD_CHANGED, user.pk, None, None),
    ]
    assert all(e["occurred_at"] is not None for e in events)
    for secret in (password, password_new, other, untrusted_name, private_session, header_address):
        assert secret not in repr(events)


@pytest.mark.parametrize("valid", (True, False))
def test_login_keeps_normal_result_if_the_audit_insert_fails(
    client, django_user_model, monkeypatch, caplog, valid
):
    password = token_urlsafe(24)
    submitted = password if valid else token_urlsafe(24)
    username = "entrada_resiliente"
    user = django_user_model.objects.create_user(username=username, password=password)
    rejected_kind = "auditoria_no_valida"

    def fail_insert(*args, **kwargs):
        AuditEvent.objects.create(kind=rejected_kind)

    monkeypatch.setattr(signals, "record_event", fail_insert)
    peer = "192.0.2.87"
    response = client.post(
        reverse("accounts:login"), {"username": username, "password": submitted}, REMOTE_ADDR=peer
    )

    if valid:
        assert response.status_code == 302 and response.headers["Location"] == reverse("dashboard:control")
        assert client.session["_auth_user_id"] == str(user.pk)
    else:
        assert response.status_code == 200
        assert response.context["form"].non_field_errors()
        assert "_auth_user_id" not in client.session
    assert not AuditEvent.objects.exists()
    notices = [record for record in caplog.records if record.name == signals.__name__]
    assert len(notices) == 1 and not notices[0].exc_info
    kind = EventKind.LOGIN_SUCCEEDED if valid else EventKind.LOGIN_FAILED
    assert kind in notices[0].getMessage()
    for value in (username, password, submitted, peer, rejected_kind):
        assert value not in notices[0].getMessage()


def test_audit_reader_requires_native_grant_and_cannot_write(client, people, django_user_model):
    admin, ordinary = people
    path = reverse("audit:history")
    tech = django_user_model.objects.create_user(username="tecnica", is_staff=True, is_superuser=True)
    for user in (ordinary, tech):
        client.force_login(user, backend=BACKEND)
        assert client.get(path).status_code == 403
    assert not ordinary.has_perm("audit.view_auditevent")
    assert admin.has_perm("audit.view_auditevent")
    client.force_login(admin, backend=BACKEND)
    AuditEvent.objects.bulk_create(
        [AuditEvent(kind=EventKind.LOGIN_FAILED, address="192.0.2.82") for _ in range(26)]
    )
    initial = AuditEvent.objects.count()
    response = client.get(path, {"tipo": EventKind.LOGIN_FAILED})
    assert response.status_code == 200
    assert "no-store" in response.headers["Cache-Control"]
    assert "tipo=login_failed&amp;page=2" in response.content.decode()
    assert len(response.context["page_obj"].object_list) == 10
    second = client.get(path, {"tipo": EventKind.LOGIN_FAILED, "page": 2})
    assert len(second.context["page_obj"].object_list) == 10
    assert "Rol Administrador asignado" not in [e.get_kind_display() for e in second.context["page_obj"]]
    assert client.post(path, {"tipo": EventKind.LOGIN_FAILED}).status_code == 405
    assert AuditEvent.objects.count() == initial
    assert set(
        Permission.objects.filter(content_type__app_label="audit").values_list("codename", flat=True)
    ) == {"view_auditevent"}


def test_admin_events_match_the_actual_changes_and_noops_do_not_log(client, people, django_user_model):
    admin, initial = people
    client.force_login(admin, backend=BACKEND)
    password = token_urlsafe(24)
    assert (
        client.post(
            reverse("users:create"), {"username": "cuenta_nueva", "password1": password, "password2": password}
        ).status_code
        == 302
    )
    new = django_user_model.objects.get(username="cuenta_nueva")
    assert (
        client.post(
            reverse("users:edit", args=[new.pk]), {"username": new.username, "first_name": "Ana"}
        ).status_code
        == 302
    )
    status = reverse("users:status", args=[new.pk])
    for action in ("deactivate", "deactivate", "activate"):
        assert client.post(status, {"action": action}).status_code == 302
    role = reverse("roles:change", args=[initial.pk])
    for value in ("admin", "admin", "common"):
        assert client.post(role, {"role": value}).status_code == 302
    assert list(
        AuditEvent.objects.filter(actor=admin, subject__isnull=False)
        .order_by("pk")
        .values_list("kind", "subject_id", "address")
    ) == [
        (EventKind.USER_CREATED, new.pk, None),
        (EventKind.USER_UPDATED, new.pk, None),
        (EventKind.USER_DEACTIVATED, new.pk, None),
        (EventKind.USER_ACTIVATED, new.pk, None),
        (EventKind.ADMIN_GRANTED, initial.pk, None),
        (EventKind.ADMIN_REVOKED, initial.pk, None),
    ]
    assert (
        AuditEvent.objects.filter(kind=EventKind.ADMIN_GRANTED, actor__isnull=True, subject=admin).count() == 1
    )


@pytest.mark.parametrize("operation", ("create", "edit", "password", "role", "status"))
def test_failed_audit_write_rolls_back_state(client, people, monkeypatch, django_user_model, operation):
    admin, target = people
    password = token_urlsafe(24)
    admin.set_password(password)
    admin.save(update_fields=["password"])
    client.force_login(admin, backend=BACKEND)
    before = target.session_version
    original_events = list(AuditEvent.objects.values())
    replacement = token_urlsafe(24)

    def fail_record(*args, **kwargs):
        raise DatabaseError("simulated audit error")

    monkeypatch.setattr(roles, "record_event", fail_record)
    monkeypatch.setattr(users, "record_event", fail_record)
    monkeypatch.setattr(accounts, "record_event", fail_record)
    inputs = {
        "create": (
            "users:create",
            (),
            {"username": "no_crear", "password1": replacement, "password2": replacement},
        ),
        "edit": ("users:edit", (target.pk,), {"username": target.username, "first_name": "No cambiar"}),
        "password": (
            "accounts:password_change",
            (),
            {"old_password": password, "new_password1": replacement, "new_password2": replacement},
        ),
        "role": ("roles:change", (target.pk,), {"role": "admin"}),
        "status": ("users:status", (target.pk,), {"action": "deactivate"}),
    }
    route, args, fields = inputs[operation]
    with pytest.raises(DatabaseError, match="simulated audit error"):
        client.post(reverse(route, args=args), fields)
    admin.refresh_from_db()
    target.refresh_from_db()
    assert not django_user_model.objects.filter(username="no_crear").exists()
    assert target.first_name == ""
    assert admin.check_password(password)
    assert target.is_active and target.session_version == before and not target.groups.exists()
    assert list(AuditEvent.objects.values()) == original_events


def test_history_rechecks_cached_permissions_and_session_version(people, django_user_model):
    admin, _ = people
    assert admin.has_perm("audit.view_auditevent")
    grant = Permission.objects.get(content_type__app_label="audit", codename="view_auditevent")
    group = Group.objects.get(name="Administrador")
    group.permissions.remove(grant)
    request = RequestFactory().get(reverse("audit:history"))
    request.user = admin
    with pytest.raises(PermissionDenied):
        history(request)

    group.permissions.add(grant)
    django_user_model.objects.filter(pk=admin.pk).update(session_version=admin.session_version + 1)
    with pytest.raises(PermissionDenied):
        history(request)


def migration_audit_policy():
    migration = import_module("apps.audit.migrations.0002_grant_audit_view")
    apps = MigrationLoader(None).project_state([("audit", "0002_grant_audit_view")]).apps
    editor = SimpleNamespace(connection=connection)
    previous = Permission.objects.filter(
        content_type__app_label="accounts",
        content_type__model="user",
        codename__in=OLD_CODENAMES,
    )
    return migration, apps, editor, previous


def test_audit_permission_upgrade_and_rollback_for_the_original_admin_group():
    migration, apps, editor, previous = migration_audit_policy()
    group = Group.objects.create(name="Administrador")
    group.permissions.set(previous)
    migration.grant_audit_view(apps, editor)
    assert set(group.permissions.values_list("codename", flat=True)) == {*OLD_CODENAMES, "view_auditevent"}
    migration.revoke_audit_view(apps, editor)
    assert set(group.permissions.values_list("pk", flat=True)) == set(previous.values_list("pk", flat=True))


@pytest.mark.parametrize("variant", ("extra", "missing", "other_name"))
def test_migration_does_not_change_custom_group_permissions(variant):
    migration, apps, editor, previous = migration_audit_policy()
    group = Group.objects.create(name="Grupo propio" if variant == "other_name" else "Administrador")
    group.permissions.set(previous)
    if variant == "extra":
        group.permissions.add(
            Permission.objects.get(content_type__app_label="accounts", codename="delete_user")
        )
    elif variant == "missing":
        group.permissions.remove(previous.get(codename="change_user"))
    old_ids = set(group.permissions.values_list("pk", flat=True))
    migration.grant_audit_view(apps, editor)
    assert set(group.permissions.values_list("pk", flat=True)) == old_ids
    view = Permission.objects.get(content_type__app_label="audit", codename="view_auditevent")
    group.permissions.add(view)
    migration.revoke_audit_view(apps, editor)
    assert set(group.permissions.values_list("pk", flat=True)) == old_ids | {view.pk}
