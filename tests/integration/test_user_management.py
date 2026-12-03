from secrets import token_urlsafe

import pytest
from django.contrib.auth.models import Group, Permission
from django.test import Client
from django.urls import reverse

from .postgres import postgres_markers

pytestmark = postgres_markers()


def account(model, username, **fields):
    password = token_urlsafe(28)
    return model.objects.create_user(username=username, password=password, **fields), password


def sign_in(client, identity):
    csrf = client.get(reverse("accounts:login")).cookies["csrftoken"].value
    response = client.post(
        reverse("accounts:login"),
        {"username": identity[0].username, "password": identity[1], "csrfmiddlewaretoken": csrf},
    )
    assert response.status_code == 302
    return client


def grant(user, *permissions):
    group = Group.objects.create(name=f"grupo de prueba {user.username}")
    group.permissions.set(
        Permission.objects.filter(content_type__app_label="accounts", codename__in=permissions)
    )
    assert group.permissions.count() == len(permissions)
    user.groups.add(group)


@pytest.fixture
def manager(django_user_model):
    actor = account(django_user_model, "gestor_prueba")
    grant(actor[0], "view_user", "add_user", "change_user")
    return actor


def test_plain_and_technical_staff_accounts_cannot_manage_users(django_user_model):
    subject, _ = account(django_user_model, "consulta_no_permitida")
    for username, staff in (("cuenta_normal", False), ("cuenta_tecnica", True)):
        client = sign_in(Client(), account(django_user_model, username, is_staff=staff))
        for route, args in (("users:list", ()), ("users:detail", (subject.pk,)), ("users:edit", (subject.pk,))):
            response = client.get(reverse(route, args=args))
            assert response.status_code == 403
            assert "Acceso no permitido" in response.content.decode()
        assert client.post(reverse("users:create"), {"username": "no_debe_existir"}).status_code == 403
        assert (
            client.post(reverse("users:status", args=[subject.pk]), {"action": "deactivate"}).status_code == 403
        )
    subject.refresh_from_db()
    assert subject.is_active and not django_user_model.objects.filter(username="no_debe_existir").exists()


def test_manager_lists_only_ordinary_accounts_and_searches_by_name(django_user_model, manager):
    regular, _ = account(
        django_user_model, "cuenta_busqueda", first_name="Rocío", email="datos@example.invalid"
    )
    account(django_user_model, "cuenta_oculta", is_staff=True)
    group_member, _ = account(django_user_model, "cuenta_con_grupo")
    group_member.groups.add(Group.objects.create(name="grupo reservado"))
    privileged, _ = account(django_user_model, "cuenta_permiso_directo")
    privileged.user_permissions.add(
        Permission.objects.get(content_type__app_label="accounts", codename="view_user")
    )
    client = sign_in(Client(), manager)
    response = client.get(reverse("users:list"), {"q": "rocío", "state": "active"})

    body = response.content.decode()
    assert response.status_code == 200 and "no-store" in response.headers["Cache-Control"]
    assert 'aria-label="Ver cuenta_busqueda"' in body and 'aria-label="Editar cuenta_busqueda"' in body
    assert 'aria-label="Desactivar cuenta_busqueda"' in body
    assert all(name not in body for name in ("cuenta_oculta", "cuenta_con_grupo", "cuenta_permiso_directo"))
    assert set(response.context["page_obj"].object_list) == {regular}
    assert client.get(reverse("users:detail", args=[manager[0].pk])).status_code == 404
    for user in (group_member, privileged):
        assert client.get(reverse("users:edit", args=[user.pk])).status_code == 404
        assert client.post(reverse("users:status", args=[user.pk]), {"action": "deactivate"}).status_code == 404
        user.refresh_from_db()
        assert user.is_active


def test_manager_creates_and_edits_only_profile_fields(django_user_model, manager):
    client = sign_in(Client(), manager)
    password = token_urlsafe(28)
    create = client.post(
        reverse("users:create"),
        {
            "username": "alta_demo",
            "password1": password,
            "password2": password,
            "email": "alta@example.invalid",
            "is_superuser": "on",
            "is_staff": "on",
        },
    )
    assert create.status_code == 302
    subject = django_user_model.objects.get(username="alta_demo")
    assert create.headers["Location"] == reverse("users:detail", args=[subject.pk])
    assert subject.check_password(password) and not subject.is_superuser and not subject.is_staff
    assert not subject.groups.exists() and not subject.user_permissions.exists()

    edit = client.post(
        reverse("users:edit", args=[subject.pk]),
        {
            "username": "alta_demo",
            "first_name": "Nombre",
            "email": "edicion@example.invalid",
            "is_staff": "on",
            "is_active": "",
            "password": token_urlsafe(28),
        },
    )
    assert edit.status_code == 302 and edit.headers["Location"] == create.headers["Location"]
    subject.refresh_from_db()
    assert (subject.first_name, subject.email, subject.is_active) == ("Nombre", "edicion@example.invalid", True)
    assert not subject.is_staff and subject.check_password(password)
    invalid = client.post(
        reverse("users:create"),
        {"username": "alta_demo", "password1": password, "password2": password, "email": "no-es-correo"},
    )
    assert invalid.status_code == 200 and {"username", "email"} <= set(invalid.context["form"].errors)
    assert django_user_model.objects.filter(username="alta_demo").count() == 1


def test_view_permission_does_not_allow_mutations(django_user_model):
    reader = account(django_user_model, "consulta_gestor")
    subject, _ = account(django_user_model, "cuenta_visible")
    grant(reader[0], "view_user")
    client = sign_in(Client(), reader)
    response = client.get(reverse("users:list"))
    assert response.status_code == 200
    assert 'aria-label="Ver cuenta_visible"' in response.content.decode()
    assert 'aria-label="Editar cuenta_visible"' not in response.content.decode()
    assert client.get(reverse("users:detail", args=[subject.pk])).status_code == 200
    assert client.get(reverse("users:create")).status_code == 403
    assert client.post(reverse("users:edit", args=[subject.pk]), {}).status_code == 403
    assert client.post(reverse("users:status", args=[subject.pk]), {"action": "deactivate"}).status_code == 403


def test_deactivation_requires_post_and_csrf_and_does_not_revive_previous_sessions(django_user_model, manager):
    identity = account(django_user_model, "estado_demo")
    subject = identity[0]
    observer = sign_in(Client(), identity)
    untouched_session = sign_in(Client(), identity)
    client = sign_in(Client(enforce_csrf_checks=True), manager)
    url = reverse("users:status", args=[subject.pk])
    assert client.get(url).status_code == 405
    assert client.post(url, {"action": "deactivate"}).status_code == 403

    csrf = client.get(reverse("users:detail", args=[subject.pk])).cookies.get("csrftoken")
    token = csrf.value if csrf else client.cookies["csrftoken"].value

    def set_action(action):
        return client.post(url, {"action": action, "csrfmiddlewaretoken": token})

    assert set_action("invalid").status_code == 400
    subject.refresh_from_db()
    assert subject.is_active and subject.session_version == 0

    assert set_action("deactivate").status_code == 302
    subject.refresh_from_db()
    assert not subject.is_active and subject.session_version == 1
    assert observer.get(reverse("dashboard:home")).status_code == 302
    assert set_action("deactivate").status_code == 302
    subject.refresh_from_db()
    assert subject.session_version == 1

    assert set_action("activate").status_code == 302
    subject.refresh_from_db()
    assert subject.is_active and subject.session_version == 1
    assert untouched_session.get(reverse("dashboard:home")).status_code == 302
    assert sign_in(Client(), identity).get(reverse("dashboard:home")).status_code == 200


def test_pagination_preserves_search_and_state(django_user_model, manager):
    django_user_model.objects.bulk_create(
        [django_user_model(username=f"pagina_{n:02d}") for n in range(17)]
        + [django_user_model(username="pagina_inactiva", is_active=False)]
    )
    client = sign_in(Client(), manager)
    response = client.get(reverse("users:list"), {"q": "pagina_", "state": "active"})
    page = response.context["page_obj"]
    assert page.number == 1 and len(page) == 10 and page.paginator.count == 17
    assert "?q=pagina_&amp;state=active&amp;page=2" in response.content.decode()
    last = client.get(reverse("users:list"), {"q": "pagina_", "state": "active", "page": "2"})
    assert list(last.context["page_obj"].object_list.values_list("username", flat=True)) == [
        f"pagina_{n:02d}" for n in range(10, 17)
    ]
