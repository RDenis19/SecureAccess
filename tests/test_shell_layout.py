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
