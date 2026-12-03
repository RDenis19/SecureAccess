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


def render_directory(rf, accounts, **context):
    from django.core.paginator import Paginator
    from django.template.loader import render_to_string
    from django.urls import resolve

    from tests.test_shell_layout import PanelAccount

    request = rf.get(reverse("users:list"))
    request.resolver_match = resolve(request.path)
    request.user = PanelAccount()
    return render_to_string(
        "users/list.html", {"page_obj": Paginator(accounts, 15).page(1), **context}, request=request
    )


def test_directory_retains_contact_in_a_keyboard_scrollable_table(rf):
    account = User(pk=1, username="ana_demo", first_name="Ana", email="ana@example.invalid")
    page = render_directory(rf, [account])

    assert 'role="region" aria-labelledby="directory-table-title" tabindex="0"' in page
    assert 'id="directory-table-title"' in page
    assert "Ana" in page and "ana_demo" in page and "ana@example.invalid" in page
    assert 'aria-label="Ver ana_demo"' in page
    assert 'aria-label="Editar ana_demo"' not in page


def test_directory_distinguishes_empty_list_from_no_filter_matches(rf):
    empty = render_directory(rf, [])
    filtered = render_directory(rf, [], query="sin datos")
    assert "Todavía no hay cuentas gestionables" in empty
    assert "No encontramos cuentas con estos filtros" in filtered
    assert "Ver todas las cuentas" in filtered
