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
