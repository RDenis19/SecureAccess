from datetime import timedelta
from secrets import token_urlsafe

import pytest
from django.apps import apps
from django.contrib.auth.hashers import identify_hasher
from django.contrib.sessions.models import Session
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from .postgres import postgres_markers

pytestmark = postgres_markers()


@pytest.fixture
def account(django_user_model):
    password = token_urlsafe(24)
    user = django_user_model.objects.create_user(username="usuario_de_prueba", password=password)
    return user, password


def login(client, account, **extra):
    user, password = account
    return client.post(reverse("accounts:login"), {"username": user.username, "password": password, **extra})


def test_login_rotates_session_and_does_not_accept_an_external_return(client, account, settings):
    session = client.session
    session["sample"] = "pre-login"
    session.save()
    previous = session.session_key

    response = login(client, account, next="https://otro-sitio.invalid/")
    current = client.session.session_key

    assert response.headers["Location"] == reverse("dashboard:control")
    assert previous != current and not Session.objects.filter(session_key=previous).exists()
    cookie = response.cookies[settings.SESSION_COOKIE_NAME]
    assert cookie["httponly"] and cookie["samesite"] == "Lax" and not cookie["expires"]
    assert identify_hasher(account[0].password).algorithm == "argon2"
    entry = client.get(reverse("core:home"))
    assert entry.status_code == 302 and entry.headers["Location"] == reverse("dashboard:home")
    panel = client.get(reverse("dashboard:home"))
    assert panel.status_code == 200 and account[0].username in panel.content.decode()
    assert "no-store" in panel.headers["Cache-Control"]


def test_post_logout_and_server_expiration_invalidate_sessions(client, account, settings):
    login(client, account)
    old_key = client.session.session_key
    logout = client.post(reverse("accounts:logout"))
    assert logout.headers["Location"] == reverse("accounts:login")
    assert not Session.objects.filter(session_key=old_key).exists()
    assert client.get(reverse("dashboard:home")).status_code == 302

    login(client, account)
    current = client.session.session_key
    session = Session.objects.get(session_key=current)
    assert timedelta(minutes=29) < session.expire_date - timezone.now() <= timedelta(minutes=30)
    Session.objects.filter(session_key=current).update(expire_date=timezone.now() - timedelta(seconds=1))

    assert client.get(reverse("dashboard:home")).status_code == 302
    assert settings.SESSION_COOKIE_AGE == 1800


def test_password_change_validates_old_password_and_invalidates_other_sessions(client, account):
    other = Client()
    login(client, account)
    login(other, account)
    view = reverse("accounts:password_change")
    replacement = token_urlsafe(24)
    data = {"new_password1": replacement, "new_password2": replacement}
    wrong = client.post(view, {"old_password": token_urlsafe(24), **data})

    assert wrong.status_code == 200 and "old_password" in wrong.context["form"].errors
    assert account[0].check_password(account[1])
    changed = client.post(view, {"old_password": account[1], **data}, follow=True)

    assert changed.status_code == 200 and "Tu contraseña se actualizó." in changed.content.decode()
    assert client.get(reverse("dashboard:home")).status_code == 200
    assert other.get(reverse("dashboard:home")).status_code == 302
    account[0].refresh_from_db()
    assert account[0].check_password(replacement) and not account[0].check_password(account[1])


def test_failed_attempts_lock_temporarily_without_saving_form_secrets(account, settings):
    client = Client(enforce_csrf_checks=True)
    login_url = reverse("accounts:login")
    csrf = client.get(login_url).cookies[settings.CSRF_COOKIE_NAME].value
    incorrect = token_urlsafe(24)
    form = {"username": account[0].username, "password": incorrect, "csrfmiddlewaretoken": csrf}
    for _ in range(settings.AXES_FAILURE_LIMIT - 1):
        reply = client.post(login_url, form)
        assert (
            reply.status_code == 200
            and "El usuario o la contraseña no son correctos." in reply.content.decode()
        )

    locked = client.post(login_url, form)
    assert locked.status_code == 429
    assert "Demasiados intentos" in locked.content.decode() and "no-store" in locked.headers["Cache-Control"]

    attempts = apps.get_model("axes", "AccessAttempt")
    attempt = attempts.objects.get(username=account[0].username)
    assert all(secret not in attempt.post_data for secret in (incorrect, csrf))
    attempts.objects.filter(pk=attempt.pk).update(attempt_time=timezone.now() - timedelta(minutes=16))
    assert login(client, account, csrfmiddlewaretoken=csrf).status_code == 302
