from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from threading import Barrier

import pytest
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import close_old_connections, connection, connections
from django.urls import reverse

from apps.access_control import views

from .postgres import postgres_markers

pytestmark = postgres_markers()

ADMIN, COMMON = "Administrador", "Usuario común"
BACKEND = "django.contrib.auth.backends.ModelBackend"


def new_account(model, username, **fields):
    return model.objects.create_user(username, password="solo-para-pruebas-locales-00", **fields)


@pytest.fixture
def identities(django_user_model):
    actor = new_account(django_user_model, "gestor_rbac")
    target = new_account(django_user_model, "cuenta_rbac")
    call_command("preparar_roles", administrador=actor.username, stdout=StringIO())
    actor.refresh_from_db()
    return actor, target


def test_bootstrap_is_explicit_idempotent_and_does_not_create_accounts(django_user_model, identities):
    actor, target = identities
    original_version = django_user_model.objects.get(pk=actor.pk).session_version
    call_command("preparar_roles", administrador=actor.username, stdout=StringIO())
    with pytest.raises(CommandError):
        call_command("preparar_roles", administrador=target.username, stdout=StringIO())
    actor.refresh_from_db()
    assert django_user_model.objects.count() == 2
    assert not actor.is_staff and not actor.is_superuser
    assert actor.session_version == original_version
    assert set(actor.groups.values_list("name", flat=True)) == {ADMIN}
    assert Group.objects.get(name=COMMON).permissions.count() == 0
    assert actor.get_group_permissions() == {
        "accounts.view_user",
        "accounts.add_user",
        "accounts.change_user",
        "accounts.assign_access_role",
        "audit.view_auditevent",
    }


def test_roles_guard_distinguishes_admin_from_technical_and_existing_accounts(
    client, identities, django_user_model
):
    actor, target = identities
    role_list = reverse("roles:list")
    change = reverse("roles:change", args=[target.pk])
    tech = new_account(django_user_model, "superusuario_tecnico", is_superuser=True, is_staff=True)
    for other in (target, tech):
        client.force_login(other, backend=BACKEND)
        assert client.get(role_list).status_code == 403
        assert client.post(change, {"role": "admin"}).status_code == 403
    assert not target.groups.exists()
    client.force_login(actor, backend=BACKEND)
    assert client.get(reverse("users:list")).status_code == 200
    assert client.get(reverse("roles:change", args=[actor.pk])).status_code == 404
    assert client.get(reverse("roles:change", args=[tech.pk])).status_code == 404


def test_role_assignment_rotates_sessions_then_common_can_be_managed(client, identities):
    actor, target = identities
    old = client.__class__()
    old.force_login(target, backend=BACKEND)
    client.force_login(actor, backend=BACKEND)
    role_list = reverse("roles:list")
    change = reverse("roles:change", args=[target.pk])
    assert "Usuario común" in client.get(role_list).content.decode()
    first = target.session_version
    assert client.post(change, {"role": "common"}).status_code == 302
    assert not target.groups.exists()
    assert client.post(change, {"role": "admin"}).status_code == 302
    target.refresh_from_db()
    assert target.session_version == first + 1
    assert set(target.groups.values_list("name", flat=True)) == {ADMIN}
    assert old.get(reverse("dashboard:home")).status_code == 302
    assert client.get(reverse("users:detail", args=[target.pk])).status_code == 404
    old.force_login(target, backend=BACKEND)
    assert old.get(role_list).status_code == 200
    assert client.post(change, {"role": "common"}).status_code == 302
    target.refresh_from_db()
    assert set(target.groups.values_list("name", flat=True)) == {COMMON}
    assert target.session_version == first + 2
    assert old.get(reverse("dashboard:home")).status_code == 302
    assert client.get(reverse("users:detail", args=[target.pk])).status_code == 200


def test_managers_cannot_change_users_with_external_groups_or_direct_grants(
    client, identities, django_user_model
):
    actor, target = identities
    other = new_account(django_user_model, "fuera_del_rol")
    group = Group.objects.create(name="Grupo externo")
    target.groups.add(group)
    permission = Permission.objects.get(content_type__app_label="accounts", codename="view_user")
    other.user_permissions.add(permission)
    client.force_login(actor, backend=BACKEND)
    for account in (target, other):
        path = reverse("roles:change", args=[account.pk])
        assert client.post(path, {"role": "admin"}).status_code == 404
        account.refresh_from_db()
        assert account.session_version == 0
    assert set(target.groups.values_list("name", flat=True)) == {group.name}
    assert set(other.user_permissions.values_list("pk", flat=True)) == {permission.pk}


def test_role_change_validates_csrf_roles_and_policy(client, identities):
    actor, target = identities
    protected = client.__class__(enforce_csrf_checks=True)
    protected.force_login(actor, backend=BACKEND)
    change = reverse("roles:change", args=[target.pk])
    response = protected.get(change)
    assert response.status_code == 200
    assert protected.post(change, {"role": "admin"}).status_code == 403
    token = response.cookies["csrftoken"].value
    assert protected.post(change, {"role": "otro", "csrfmiddlewaretoken": token}).status_code == 400
    assert not target.groups.exists()
    common = Group.objects.get(name=COMMON)
    common.permissions.add(Permission.objects.get(content_type__app_label="accounts", codename="view_user"))
    assert protected.post(change, {"role": "admin", "csrfmiddlewaretoken": token}).status_code == 403
    assert not target.groups.exists()


def test_user_write_checks_current_role_after_request_authorization(
    client, identities, django_user_model, monkeypatch
):
    actor, target = identities
    other_admin = new_account(django_user_model, "administrador_segundo")
    other_admin.groups.add(Group.objects.get(name=ADMIN))
    authorized = client.__class__()
    authorized.force_login(other_admin, backend=BACKEND)
    client.force_login(actor, backend=BACKEND)

    has_perm = ModelBackend.has_perm

    def revoke_after_initial_check(backend, user, permission, obj=None):
        allowed = has_perm(backend, user, permission, obj)
        if allowed and user.pk == actor.pk and permission == "accounts.change_user":
            monkeypatch.setattr(ModelBackend, "has_perm", has_perm)
            response = authorized.post(reverse("roles:change", args=[actor.pk]), {"role": "common"})
            assert response.status_code == 302
        return allowed

    monkeypatch.setattr(ModelBackend, "has_perm", revoke_after_initial_check)
    response = client.post(reverse("users:status", args=[target.pk]), {"action": "deactivate"})
    assert response.status_code == 403
    target.refresh_from_db()
    assert target.is_active


@pytest.mark.django_db(transaction=True)
def test_concurrent_role_changes_keep_one_authorized_administrator(client, identities, monkeypatch):
    if connection.vendor != "postgresql":
        pytest.skip("La prueba concurrente necesita los bloqueos reales de PostgreSQL.")
    first, second = identities
    admin = Group.objects.get(name=ADMIN)
    second.groups.add(admin)
    second_client = client.__class__()
    client.force_login(first, backend=BACKEND)
    second_client.force_login(second, backend=BACKEND)
    start = Barrier(2, timeout=8)
    change_role = views.change_role

    def before_transaction(*args):
        start.wait()
        return change_role(*args)

    def change(session, subject):
        close_old_connections()
        try:
            return session.post(reverse("roles:change", args=[subject.pk]), {"role": "common"})
        finally:
            connections.close_all()

    monkeypatch.setattr(views, "change_role", before_transaction)
    with ThreadPoolExecutor(max_workers=2) as pool:
        one = pool.submit(change, client, second)
        two = pool.submit(change, second_client, first)
        results = [one.result(timeout=15), two.result(timeout=15)]
    assert sorted(result.status_code for result in results) == [302, 403]
    winner = next(result for result in results if result.status_code == 302)
    assert winner.headers["Location"] == reverse("roles:list")
    assert admin.user_set.count() == 1
