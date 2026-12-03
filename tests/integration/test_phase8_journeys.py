from io import StringIO
from runpy import run_module
from secrets import token_urlsafe

import pytest
from django.contrib.auth.hashers import identify_hasher
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from apps.audit.models import AuditEvent, EventKind

from .postgres import postgres_markers

pytestmark = postgres_markers()


@pytest.fixture
def browser():
    return Client(enforce_csrf_checks=True)


@pytest.fixture
def account(django_user_model):
    password = token_urlsafe(24)
    user = django_user_model.objects.create_user(username="cuenta_ficticia", password=password)
    return user, password


@pytest.fixture
def manager(account):
    call_command("preparar_roles", administrador=account[0].username, stdout=StringIO())
    return account


def send_form(browser, settings, path, data, *, secure=False):
    cookie = browser.cookies[settings.CSRF_COOKIE_NAME].value
    extras = {"HTTP_REFERER": f"https://testserver{path}"} if secure else {}
    return browser.post(path, {**data, "csrfmiddlewaretoken": cookie}, secure=secure, **extras)


def sign_in(browser, settings, username, password, *, secure=False):
    path = reverse("accounts:login")
    assert browser.get(path, secure=secure).status_code == 200
    return send_form(browser, settings, path, {"username": username, "password": password}, secure=secure)


def test_valid_admin_login_opens_dashboard_directly(browser, settings, manager):
    user, password = manager
    result = sign_in(browser, settings, user.username, password)
    assert result.status_code == 302 and result.headers["Location"] == reverse("dashboard:control")
    assert browser.session["_auth_user_id"] == str(user.pk)

    panel = browser.get(result.headers["Location"])
    assert panel.status_code == 200 and b'id="admin-overview"' in panel.content


def test_valid_login_opens_the_own_account_and_creates_a_session(browser, settings, account):
    user, password = account
    result = sign_in(browser, settings, user.username, password)
    assert result.status_code == 302 and result.headers["Location"] == reverse("dashboard:control")
    assert browser.session["_auth_user_id"] == str(user.pk)
    assert Session.objects.filter(session_key=browser.session.session_key).exists()
    assert identify_hasher(user.password).algorithm == "argon2"
    panel = browser.get(result.headers["Location"], follow=True)
    assert panel.redirect_chain == [(reverse("dashboard:home"), 302)]
    assert panel.status_code == 200 and user.username in panel.content.decode()


def test_invalid_login_keeps_the_session_anonymous(browser, settings, account):
    user, _ = account
    result = sign_in(browser, settings, user.username, token_urlsafe(24))
    assert result.status_code == 200 and result.context["form"].non_field_errors()
    assert "El usuario o la contraseña no son correctos." in result.content.decode()
    assert "_auth_user_id" not in browser.session
    assert browser.get(reverse("dashboard:home")).status_code == 302
    event = AuditEvent.objects.get(kind=EventKind.LOGIN_FAILED)
    assert event.actor_id is None and event.subject_id is None


def test_common_account_has_own_panel_but_not_privileged_pages(browser, settings, account):
    user, password = account
    assert sign_in(browser, settings, user.username, password).status_code == 302
    panel = browser.get(reverse("dashboard:home"))
    assert panel.status_code == 200
    for route in ("users:list", "roles:list", "audit:history"):
        path = reverse(route)
        assert f'href="{path}"' not in panel.content.decode()
        assert browser.get(path).status_code == 403


def test_invalid_account_form_and_missing_csrf_do_not_change_state(
    browser, settings, manager, django_user_model
):
    user, password = manager
    assert sign_in(browser, settings, user.username, password).status_code == 302
    create = reverse("users:create")
    candidate = {"username": "cuenta_no_guardada", "password1": token_urlsafe(24)}
    assert browser.post(create, {**candidate, "password2": candidate["password1"]}).status_code == 403
    invalid = send_form(browser, settings, create, {**candidate, "password2": token_urlsafe(24)})
    assert invalid.status_code == 200 and "password2" in invalid.context["form"].errors
    assert not django_user_model.objects.filter(username=candidate["username"]).exists()
    assert not AuditEvent.objects.filter(kind=EventKind.USER_CREATED).exists()


def test_logout_removes_the_previous_authenticated_session(browser, settings, account):
    user, password = account
    assert sign_in(browser, settings, user.username, password).status_code == 302
    previous = browser.session.session_key
    assert Session.objects.filter(session_key=previous).exists()
    result = send_form(browser, settings, reverse("accounts:logout"), {})
    assert result.status_code == 302 and result.headers["Location"] == reverse("accounts:login")
    assert str(result.cookies[settings.SESSION_COOKIE_NAME]["max-age"]) == "0"
    assert not Session.objects.filter(session_key=previous).exists()
    assert browser.get(reverse("dashboard:home")).status_code == 302
    assert "_auth_user_id" not in browser.session


def test_manager_can_complete_and_review_the_account_lifecycle(browser, settings, manager, django_user_model):
    actor, password = manager
    assert sign_in(browser, settings, actor.username, password).status_code == 302
    new_password = token_urlsafe(24)
    created = send_form(
        browser,
        settings,
        reverse("users:create"),
        {"username": "alta_ficticia", "password1": new_password, "password2": new_password},
    )
    assert created.status_code == 302
    member = django_user_model.objects.get(username="alta_ficticia")
    detail = reverse("users:detail", args=[member.pk])
    assert created.headers["Location"] == detail and member.is_active and not member.groups.exists()
    edited = send_form(
        browser,
        settings,
        reverse("users:edit", args=[member.pk]),
        {"username": member.username, "first_name": "Ana & Equipo"},
    )
    assert edited.status_code == 302
    member.refresh_from_db()
    assert member.first_name == "Ana & Equipo"
    assert "Ana &amp; Equipo" in browser.get(detail).content.decode()
    status = reverse("users:status", args=[member.pk])
    for action, active in (("deactivate", False), ("activate", True)):
        assert send_form(browser, settings, status, {"action": action}).status_code == 302
        member.refresh_from_db()
        assert member.is_active == active
    assert (
        send_form(browser, settings, reverse("roles:change", args=[member.pk]), {"role": "admin"}).status_code
        == 302
    )
    member.refresh_from_db()
    assert not member.is_superuser and not member.is_staff
    assert list(member.groups.values_list("name", flat=True)) == ["Administrador"]
    events = AuditEvent.objects.filter(subject_id=member.pk).order_by("pk")
    assert list(events.values_list("kind", "actor_id")) == [
        (kind, actor.pk)
        for kind in (
            EventKind.USER_CREATED,
            EventKind.USER_UPDATED,
            EventKind.USER_DEACTIVATED,
            EventKind.USER_ACTIVATED,
            EventKind.ADMIN_GRANTED,
        )
    ]
    history = browser.get(reverse("audit:history"), {"tipo": EventKind.ADMIN_GRANTED})
    assert history.status_code == 200 and "no-store" in history.headers["Cache-Control"]
    assert any(event.subject_id == member.pk for event in history.context["page_obj"].object_list)


def test_production_security_flags_redirect_http_and_mark_https_cookies(
    browser, settings, account, monkeypatch
):
    # Import production configuration with synthetic values, but do not select its database.
    for key, value in {
        "SECUREACCESS_SECRET_KEY": token_urlsafe(48),
        "SECUREACCESS_ALLOWED_HOSTS": "testserver",
        "SECUREACCESS_DB_NAME": "config_ficticia",
        "SECUREACCESS_DB_USER": "config_ficticia",
        "SECUREACCESS_DB_PASSWORD": token_urlsafe(24),
        "SECUREACCESS_DB_PORT": "5432",
    }.items():
        monkeypatch.setenv(key, value)
    production = run_module("config.settings.production")
    for flag in ("SECURE_SSL_REDIRECT", "SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE"):
        setattr(settings, flag, production[flag])
    login = reverse("accounts:login")
    result = browser.get(login)
    assert result.status_code == 301 and result.headers["Location"] == f"https://testserver{login}"
    form = browser.get(login, secure=True)
    assert form.status_code == 200 and form.cookies[settings.CSRF_COOKIE_NAME]["secure"]
    user, password = account
    response = send_form(
        browser, settings, login, {"username": user.username, "password": password}, secure=True
    )
    assert response.status_code == 302
    cookie = response.cookies[settings.SESSION_COOKIE_NAME]
    assert cookie["secure"] and cookie["httponly"] and cookie["samesite"] == "Lax"
