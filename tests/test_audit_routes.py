from django.urls import reverse


def test_audit_history_requires_authentication_and_disables_caching(client):
    path = reverse("audit:history")
    response = client.get(path)

    assert response.status_code == 302
    assert response.headers["Location"] == f"{reverse('accounts:login')}?next={path}"
    assert "no-store" in response.headers["Cache-Control"]


def render_history(rf, events, selected=None, number=1):
    from django.http import QueryDict
    from django.template.loader import render_to_string
    from django.urls import resolve

    from apps.audit.models import EventKind
    from apps.core.pagination import table_page
    from tests.test_shell_layout import PanelAccount

    request = rf.get(reverse("audit:history"), {"tipo": selected} if selected else None)
    request.resolver_match = resolve(request.path)
    request.user = PanelAccount()
    filters = QueryDict(mutable=True)
    if selected:
        filters["tipo"] = selected
    return render_to_string(
        "audit/history.html",
        {
            "page_obj": table_page(events, number),
            "kinds": EventKind.choices,
            "selected": selected,
            "filters": filters,
        },
        request=request,
    )


def test_audit_history_shows_real_counts_and_explicit_results(rf):
    from django.utils import timezone

    from apps.audit.models import AuditEvent, EventKind

    events = [
        AuditEvent(kind=EventKind.LOGIN_SUCCEEDED, actor_id=7, occurred_at=timezone.now()),
        AuditEvent(kind=EventKind.LOGIN_FAILED, address="2001:db8::1", occurred_at=timezone.now()),
        AuditEvent(kind=EventKind.USER_CREATED, subject_id=9, occurred_at=timezone.now()),
    ]
    page = render_history(rf, events)

    assert 'id="audit-results-title"' in page
    assert "3 eventos registrados" in " ".join(page.split())
    assert ">Correcto</span>" in page and ">Fallido</span>" in page and ">Registrado</span>" in page
    assert "2001:db8::1" in page and "#7" in page and "#9" in page
    assert 'method="post"' not in page[page.index('id="audit-title"') :]


def test_audit_empty_states_distinguish_filter_from_empty_history(rf):
    assert "Aún no hay eventos registrados" in render_history(rf, [])
    filtered = render_history(rf, [], "login_failed")
    assert "No hay eventos de este tipo" in filtered
    assert "Ver todos los eventos" in filtered


def test_audit_pagination_keeps_filter_and_marks_middle_page(rf):
    from apps.audit.models import AuditEvent, EventKind

    events = [AuditEvent(kind=EventKind.LOGIN_FAILED) for _ in range(22)]
    page = render_history(rf, events, EventKind.LOGIN_FAILED, 2)

    assert 'aria-current="page">Página 2 de 3' in page
    assert "tipo=login_failed&amp;page=1" in page
    assert "tipo=login_failed&amp;page=3" in page
    assert "11–20 de 22" in page
