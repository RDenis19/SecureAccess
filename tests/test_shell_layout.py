from django.contrib.auth.models import AnonymousUser
from django.template.loader import render_to_string
from django.urls import resolve, reverse


class PanelAccount:
    is_authenticated = True
    is_staff = False
    is_superuser = False
    username = "cuenta_demo"

    def has_perms(self, permissions):
        return False

    def has_perm(self, permission):
        return False


def render_panel(rf, user):
    request = rf.get(reverse("dashboard:home"))
    request.resolver_match = resolve(request.path)
    request.user = user
    return render_to_string("dashboard/home.html", request=request)


def test_authenticated_shell_keeps_account_navigation_and_safe_logout(rf):
    page = render_panel(rf, PanelAccount())

    assert 'id="sa-navigation"' in page
    assert 'aria-controls="sa-navigation"' in page
    assert 'class="sa-profile"' in page
    assert 'title="Inicio"' not in page
    assert f'href="{reverse("dashboard:home")}" aria-current="page"' in page
    assert f'href="{reverse("accounts:password_change")}"' in page
    assert f'method="post" action="{reverse("accounts:logout")}"' in page
    assert 'name="csrfmiddlewaretoken"' in page
    for view in ("users:list", "roles:list", "audit:history"):
        assert f'href="{reverse(view)}"' not in page


def test_public_shell_keeps_sign_in_without_account_controls(rf):
    page = render_panel(rf, AnonymousUser())

    assert f'href="{reverse("accounts:login")}"' in page
    assert 'id="sa-navigation"' not in page
    assert 'class="sa-profile"' not in page


class AdminPanelAccount(PanelAccount):
    username = "gestor_demo"

    def has_perms(self, permissions):
        return all(self.has_perm(permission) for permission in permissions)

    def has_perm(self, permission):
        return permission in {
            "accounts.view_user",
            "accounts.add_user",
            "accounts.assign_access_role",
            "audit.view_auditevent",
        }


def test_common_dashboard_limits_content_to_the_current_account(rf):
    page = render_panel(rf, PanelAccount())

    assert 'id="panel-title">Mi cuenta</h1>' in page
    assert "Hola, cuenta_demo." in page
    assert "Último inicio de sesión" in page
    assert "Sin registro" in page
    assert 'id="admin-shortcuts"' not in page


def test_admin_dashboard_uses_sidebar_without_duplicate_shortcuts(rf, monkeypatch):
    from apps.access_control.templatetags import role_navigation

    user = AdminPanelAccount()
    monkeypatch.setattr(role_navigation, "current_session_actor", lambda account, *, lock: account)
    monkeypatch.setattr(role_navigation, "configured_groups", dict)
    monkeypatch.setattr(role_navigation, "require_role_manager", lambda actor, groups: None)

    request = rf.get(reverse("dashboard:control"))
    request.resolver_match = resolve(request.path)
    request.user = user
    page = render_to_string("dashboard/control.html", {"overview": {"days": []}}, request=request)

    assert 'id="panel-title">Panel de control</h1>' in page
    assert 'aria-current="page"' in page and 'title="Inicio" aria-current="page"' in page
    assert 'id="admin-shortcuts"' not in page
    assert "Hola, gestor_demo." in page
    for view in ("users:list", "roles:list", "dashboard:home"):
        assert f'href="{reverse(view)}"' in page
    assert f'href="{reverse("users:create")}"' not in page
    assert 'id="account-summary"' not in page


def test_my_account_has_identity_and_separates_profile_from_security(rf):
    account = PanelAccount()
    account.first_name = "Ana"
    account.last_name = "Ruiz"
    account.email = "ana@example.invalid"
    account.get_full_name = lambda: "Ana Ruiz"
    page = render_panel(rf, account)

    assert 'class="sa-account-initials" aria-hidden="true">AR</span>' in page
    assert 'id="account-summary"' in page and 'id="account-security"' in page
    assert "Ana Ruiz" in page and "ana@example.invalid" in page
    assert 'class="sa-account-readonly"' in page and "Solo lectura" in page


def test_admin_profile_never_renders_operational_dashboard(rf, monkeypatch):
    from apps.access_control.templatetags import role_navigation

    admin = AdminPanelAccount()
    monkeypatch.setattr(role_navigation, "current_session_actor", lambda account, *, lock: account)
    monkeypatch.setattr(role_navigation, "configured_groups", dict)
    monkeypatch.setattr(role_navigation, "require_role_manager", lambda actor, groups: None)

    page = render_panel(rf, admin)

    assert 'id="panel-title">Mi cuenta</h1>' in page
    assert 'id="account-summary"' in page
    assert 'id="admin-overview"' not in page and 'id="admin-shortcuts"' not in page
    assert 'href="/panel/inicio/"' in page


def test_anonymous_control_requires_login_and_is_not_cached(client):
    url = reverse("dashboard:control")
    response = client.get(url)
    assert response.status_code == 302
    assert response.headers["Location"] == f"{reverse('accounts:login')}?next={url}"
    assert "no-store" in response.headers["Cache-Control"]


def test_control_renders_account_metrics_without_audit_days(rf, monkeypatch):
    from apps.dashboard.views import DashboardView

    request = rf.get(reverse("dashboard:control"))
    request.resolver_match = resolve(request.path)
    request.user = PanelAccount()
    overview = {"accounts": {"total": 1, "active": 1, "inactive": 0}, "role_count": 2}
    monkeypatch.setattr("apps.dashboard.views.administration_overview", lambda _: overview)

    for audit_data in ({}, {"days": []}):
        overview.update(audit_data)
        # No database is needed for this presentation-only example.
        response = DashboardView.get.__wrapped__(DashboardView(), request)
        assert response.status_code == 200
        assert b'id="admin-overview"' in response.content
        assert b'id="login-activity"' not in response.content
        assert b'id="recent-activity"' not in response.content


def test_dashboard_renders_a_neutral_ring_when_no_accounts_are_manageable():
    page = render_to_string(
        "dashboard/overview.html",
        {"overview": {"accounts": {"total": 0, "active": 0, "inactive": 0}, "role_count": 2}},
    )

    assert 'class="sa-donut-track"' in page
    assert 'class="sa-donut-value"' not in page
    assert "<strong>0</strong><span>Cuentas</span>" in page
    assert "Todavía no hay cuentas gestionables." in page


def test_directory_has_shared_empty_state_and_create_dialog(rf):
    from django.core.paginator import Paginator

    from apps.users.forms import CreateUserForm

    request = rf.get(reverse("users:list"))
    request.resolver_match = resolve(request.path)
    request.user = AdminPanelAccount()
    request.user.has_perms = lambda permissions: False
    page = render_to_string(
        "users/list.html",
        {"page_obj": Paginator([], 15).page(1), "create_form": CreateUserForm()},
        request=request,
    )

    assert "Todavía no hay cuentas gestionables" in page
    assert page.count('data-open-dialog="create-account-dialog"') == 2
    assert '<dialog class="sa-dialog" id="create-account-dialog"' in page
    assert '<div class="sa-dialog-body">' in page
    assert f'action="{reverse("users:create")}"' in page
    assert page.count('id="id_password1"') == 1
    assert 'name="csrfmiddlewaretoken"' in page
    assert page.count("data-password-icon") == 2
    assert page.count('class="user-password-eye-open"') == 2
    assert page.count('class="user-password-eye-closed"') == 2
    assert 'aria-label="Mostrar la contraseña"' in page
