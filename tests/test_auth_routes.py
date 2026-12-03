from urllib.parse import parse_qs, urlsplit

from django.test import Client
from django.urls import reverse


def test_login_has_a_spanish_form_and_csrf_token(client):
    response = client.get(reverse("accounts:login"))

    assert response.status_code == 200
    page = response.content.decode()
    assert "Iniciar sesión" in page
    assert 'for="id_username"' in page and 'autocomplete="username"' in page
    assert 'for="id_password"' in page and 'autocomplete="current-password"' in page
    assert 'name="csrfmiddlewaretoken"' in page
    assert "no-store" in response.headers["Cache-Control"]


def test_anonymous_requests_to_private_pages_return_to_the_login(client):
    for name in ("dashboard:home", "accounts:password_change"):
        url = reverse(name)
        response = client.get(url)
        target = urlsplit(response.headers["Location"])

        assert response.status_code == 302
        assert target.path == reverse("accounts:login")
        assert parse_qs(target.query)["next"] == [url]


def test_login_and_logout_require_csrf_and_logout_does_not_accept_get():
    client = Client(enforce_csrf_checks=True)
    logout = reverse("accounts:logout")
    assert client.get(logout).status_code == 405

    for name in ("accounts:login", "accounts:logout"):
        response = client.post(reverse(name))
        assert response.status_code == 403
        assert "Formulario vencido" in response.content.decode()


def test_browser_session_policy_uses_a_short_server_expiry(settings):
    assert settings.SESSION_ENGINE == "django.contrib.sessions.backends.db"
    assert settings.SESSION_COOKIE_AGE == 1800
    assert settings.SESSION_EXPIRE_AT_BROWSER_CLOSE is True
    assert settings.SESSION_SAVE_EVERY_REQUEST is False
    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.SESSION_COOKIE_SAMESITE == "Lax"


def test_auth_security_dependencies_are_required_and_configured(settings):
    assert "axes" in settings.INSTALLED_APPS
    assert settings.AUTHENTICATION_BACKENDS[0] == "axes.backends.AxesStandaloneBackend"
    assert settings.PASSWORD_HASHERS[0] == "django.contrib.auth.hashers.Argon2PasswordHasher"
    assert settings.AXES_LOCKOUT_PARAMETERS == [["username", "ip_address"]]
    assert settings.AXES_FAILURE_LIMIT == 5


def test_lockout_uses_the_server_address_and_returns_a_private_notice(rf):
    from apps.accounts.security import client_ip_address, lockout_response

    request = rf.get("/", REMOTE_ADDR="192.0.2.30", HTTP_X_FORWARDED_FOR="198.51.100.8")
    assert client_ip_address(request) == "192.0.2.30"
    response = lockout_response(request)

    assert response.status_code == 429
    assert "no-store" in response.headers["Cache-Control"]
    assert "Demasiados intentos" in response.content.decode()


def test_password_change_explains_session_effect_and_keeps_existing_fields(rf):
    from django.contrib.auth.forms import PasswordChangeForm
    from django.template.loader import render_to_string
    from django.urls import resolve

    from apps.accounts.models import User
    from tests.test_shell_layout import PanelAccount

    path = reverse("accounts:password_change")
    request = rf.get(path)
    request.resolver_match = resolve(path)
    request.user = PanelAccount()
    form = PasswordChangeForm(user=User(username="cuenta_demo"), data={})
    page = render_to_string("accounts/password_change.html", {"form": form}, request=request)

    assert 'id="password-session-title"' in page
    assert "Tu sesión actual seguirá abierta" in page
    assert "<legend>Credenciales</legend>" in page
    for field in ("old_password", "new_password1", "new_password2"):
        assert f'type="password" name="{field}"' in page
        assert f'id="id_{field}_error"' in page
    assert f'method="post" action="{path}"' in page
    assert 'name="csrfmiddlewaretoken"' in page


def test_sign_in_keeps_django_fields_and_a_local_password_toggle(client):
    path = reverse("accounts:login")
    response = client.get(path, {"next": reverse("dashboard:home")})
    html = response.content.decode()

    assert "Bienvenido a IdentiCore" in html
    assert 'class="sa-public sa-signin-screen"' in html
    assert 'class="sa-signin-eye-open"' in html and 'class="sa-signin-eye-closed"' in html
    assert 'id="sa-navigation"' not in html
    assert 'type="password" name="password"' in html
    assert 'aria-controls="id_password"' in html and 'data-signin-eye' in html
    assert f'name="next" value="{reverse("dashboard:home")}"' in html
    assert 'name="csrfmiddlewaretoken"' in html


def test_error_views_show_safe_recovery_without_internal_details(client, rf, settings):
    from django.views.defaults import permission_denied, server_error

    settings.DEBUG = False
    missing = client.get("/pagina-que-no-existe/")
    denied = permission_denied(rf.get("/"), Exception("dato interno ficticio"))
    broken = server_error(rf.get("/"))

    for response, code, title in (
        (missing, 404, "Página no disponible"),
        (denied, 403, "Acceso no permitido"),
        (broken, 500, "No pudimos cargar la página"),
    ):
        html = response.content.decode()
        assert response.status_code == code
        assert f"Error {code}" in html and title in html
        assert "Volver al inicio" in html
        assert "dato interno ficticio" not in html
    assert "sa-navigation" not in broken.content.decode()


def test_successful_login_defaults_to_inicio(client, monkeypatch):
    from types import SimpleNamespace

    account = SimpleNamespace(is_active=True)
    monkeypatch.setattr("django.contrib.auth.forms.authenticate", lambda request, **kwargs: account)
    monkeypatch.setattr("django.contrib.auth.views.auth_login", lambda request, user: None)

    response = client.post(reverse("accounts:login"), {"username": "demo", "password": "example"})

    assert response.status_code == 302
    assert response.headers["Location"] == reverse("dashboard:control")
