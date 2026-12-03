from django.urls import reverse


def test_role_routes_require_login_and_are_not_cached(client):
    for name, args in (("roles:list", ()), ("roles:change", (1,))):
        path = reverse(name, args=args)
        response = client.get(path)
        assert response.status_code == 302
        assert response.headers["Location"] == f"{reverse('accounts:login')}?next={path}"
        assert "no-store" in response.headers["Cache-Control"]


def render_roles(rf, name, **context):
    from django.template.loader import render_to_string
    from django.urls import resolve

    from tests.test_shell_layout import PanelAccount

    args = [context["account"].pk] if name == "form" else []
    request = rf.get(reverse("roles:change" if name == "form" else "roles:list", args=args))
    request.resolver_match = resolve(request.path)
    request.user = PanelAccount()
    return render_to_string(f"roles/{name}.html", context, request=request)


def test_roles_catalog_separates_capabilities_from_account_actions(rf):
    from django.core.paginator import Paginator

    from apps.accounts.models import User

    common = User(pk=7, username="cuenta_demo")
    page = render_roles(rf, "list", page_obj=Paginator([common], 15).page(1), username_limit=150)

    assert 'id="role-catalog-title"' in page and 'id="role-assignment-title"' in page
    assert "Consultar la bitácora de auditoría" in page
    assert '<span class="sa-role-badge sa-role-badge--common">Usuario común</span>' in page
    assert f'href="{reverse("roles:change", args=[7])}"' in page
    assert 'aria-label="Cambiar rol de cuenta_demo"' in page


def test_role_change_presents_impact_and_keeps_csrf_and_validation(rf):
    from apps.access_control.forms import RoleForm
    from apps.accounts.models import User

    page = render_roles(
        rf,
        "form",
        account=User(pk=7, username="cuenta_demo"),
        current_role="Usuario común",
        form=RoleForm(data={"role": ""}),
    )

    assert 'id="role-impact-title"' in page and "tendrá que iniciar sesión de nuevo" in page
    assert page.count("Nuevo rol") == 1
    assert 'for="id_role"' in page
    assert 'name="csrfmiddlewaretoken"' in page and 'name="role"' in page
    assert 'aria-invalid="true"' in page
    assert "Guardar rol</button>" in page
