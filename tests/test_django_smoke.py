from django.contrib.auth import get_user_model
from django.urls import reverse


def test_root_redirects_anonymous_visitors_directly_to_login(client):
    response = client.get(reverse("core:home"))

    assert response.status_code == 302
    assert response.headers["Location"] == reverse("accounts:login")
    assert "no-store" in response.headers["Cache-Control"]


def test_application_uses_the_custom_user_and_database_settings(settings):
    assert get_user_model()._meta.label == "accounts.User"
    assert settings.SESSION_ENGINE == "django.contrib.sessions.backends.db"
    assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql"
    assert settings.DATABASES["default"]["TEST"]["NAME"].startswith("test_")
