from django.urls import reverse


def test_audit_history_requires_authentication_and_disables_caching(client):
    path = reverse("audit:history")
    response = client.get(path)

    assert response.status_code == 302
    assert response.headers["Location"] == f"{reverse('accounts:login')}?next={path}"
    assert "no-store" in response.headers["Cache-Control"]
