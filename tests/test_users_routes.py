from urllib.parse import parse_qs, urlsplit

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.hashers import make_password
from django.urls import reverse

from apps.accounts.models import User


def test_every_management_route_requires_authentication(client):
    routes = (
        ("get", "users:list", ()),
        ("get", "users:create", ()),
        ("get", "users:detail", (1,)),
        ("get", "users:edit", (1,)),
        ("post", "users:status", (1,)),
    )
    for method, name, args in routes:
        path = reverse(name, args=args)
        response = getattr(client, method)(path)

        assert response.status_code == 302
        destination = urlsplit(response.headers["Location"])
        assert destination.path == reverse("accounts:login")
        assert parse_qs(destination.query).get("next") == [path]
        assert "no-store" in response.headers["Cache-Control"]


def test_session_version_preserves_legacy_hash_and_rotates_current_and_fallback(settings):
    settings.SECRET_KEY_FALLBACKS = [settings.SECRET_KEY[::-1]]
    account = User(password=make_password(None))
    assert account.session_version == 0

    original = account.get_session_auth_hash()
    original_fallback = list(account.get_session_auth_fallback_hash())
    assert original == AbstractBaseUser._get_session_auth_hash(account)
    assert original_fallback == [
        AbstractBaseUser._get_session_auth_hash(account, secret=settings.SECRET_KEY_FALLBACKS[0])
    ]

    account.session_version += 1

    assert account.get_session_auth_hash() != original
    assert list(account.get_session_auth_fallback_hash()) != original_fallback


def test_account_migration_only_adds_the_session_version():
    from django.db.migrations.loader import MigrationLoader

    graph = MigrationLoader(None)
    old = graph.project_state([("accounts", "0001_initial")]).apps.get_model("accounts", "User")
    new = graph.project_state([("accounts", "0002_user_session_version")]).apps.get_model("accounts", "User")

    old_fields = {field.name for field in old._meta.local_fields}
    assert {field.name for field in new._meta.local_fields} == old_fields | {"session_version"}
    assert new._meta.get_field("session_version").get_default() == 0


def test_users_layout_uses_vendored_bootstrap_and_local_icons():
    from django.contrib.staticfiles import finders
    from django.template.loader import render_to_string

    stylesheet = "users/vendor/bootstrap-5.3.9/bootstrap.min.css"
    assert finders.find(stylesheet)
    html = render_to_string("users/layout.html")
    assert stylesheet in html and "cdn.jsdelivr.net" not in html
    for name in ("eye", "pencil", "person-plus", "pause-circle", "play-circle"):
        assert finders.find(f"users/vendor/bootstrap-icons-1.13.2/{name}.svg")
