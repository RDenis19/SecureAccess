from django.urls import reverse


def test_role_routes_require_login_and_are_not_cached(client):
    for name, args in (("roles:list", ()), ("roles:change", (1,))):
        path = reverse(name, args=args)
        response = client.get(path)
        assert response.status_code == 302
        assert response.headers["Location"] == f"{reverse('accounts:login')}?next={path}"
        assert "no-store" in response.headers["Cache-Control"]
