from datetime import timedelta
from io import StringIO
from secrets import token_urlsafe

import pytest
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent, EventKind
from apps.dashboard.services import administration_overview

from .postgres import postgres_markers

pytestmark = postgres_markers()


@pytest.fixture
def records(django_user_model):
    manager = django_user_model.objects.create_user(username="gestor_panel", password=token_urlsafe(24))
    call_command("preparar_roles", administrador=manager.username, stdout=StringIO())
    common = django_user_model.objects.create_user(username="cuenta_panel")
    django_user_model.objects.create_user(username="cuenta_pausada", is_active=False)
    staff = django_user_model.objects.create_user(username="cuenta_interna", is_staff=True)
    AuditEvent.objects.create(kind=EventKind.LOGIN_SUCCEEDED, actor=common)
    AuditEvent.objects.create(kind=EventKind.LOGIN_FAILED)
    older = AuditEvent.objects.create(kind=EventKind.LOGIN_FAILED)
    AuditEvent.objects.filter(pk=older.pk).update(occurred_at=timezone.now() - timedelta(days=8))
    for _ in range(5):
        AuditEvent.objects.create(kind=EventKind.USER_UPDATED, actor=manager, address="192.0.2.4")
    return manager, common, staff, older


def test_admin_panel_reads_scoped_counts_and_recent_activity(client, records):
    manager, _, _, older = records
    manager.refresh_from_db()
    client.force_login(manager)
    response = client.get(reverse("dashboard:control"))

    assert response.status_code == 200
    assert "no-store" in response.headers["Cache-Control"]
    assert response.context["overview"]["accounts"] == {"total": 2, "active": 1, "inactive": 1}
    assert response.context["overview"]["role_count"] == 2
    assert response.context["overview"]["failed_count"] == 1
    days = response.context["overview"]["days"]
    assert len(days) == 7
    # Django emits a second successful event when the manager opens a session.
    assert [(day["success"], day["failed"]) for day in days] == [(0, 0)] * 6 + [(2, 1)]
    events = response.context["overview"]["recent_events"]
    assert len(events) == 6
    assert older.pk not in [event.pk for event in events]
    for event in events:
        assert {"address", "subject_id"} <= event.get_deferred_fields()
    assert b"192.0.2.4" not in response.content
    assert b'id="admin-overview"' in response.content
    assert b'id="recent-activity"' in response.content
    assert b'class="sa-plot-line"' in response.content
    assert b'stroke-dasharray="50 100"' in response.content
    assert b'id="account-summary"' not in response.content
    with CaptureQueriesContext(connection) as captured:
        profile = client.get(reverse("dashboard:home"))
    assert not any("audit_auditevent" in query["sql"] for query in captured)
    assert profile.status_code == 200 and 'id="account-summary"' in profile.content.decode()
    assert b'id="recent-activity"' not in profile.content


@pytest.mark.parametrize("position", [1, 2])
def test_non_admin_panel_has_no_global_data_in_context_or_html(client, records, position):
    client.force_login(records[position])
    response = client.get(reverse("dashboard:control"))

    assert response.status_code == 302
    assert response.headers["Location"] == reverse("dashboard:home")
    assert b'id="admin-overview"' not in response.content
    assert b'id="recent-activity"' not in response.content
    assert b"gestor_panel" not in response.content


@pytest.mark.parametrize("variant", ["direct", "dual", "drift"])
def test_inconsistent_privileges_do_not_expose_aggregate_or_events(client, records, variant):
    manager, common, _, _ = records
    if variant == "direct":
        actor = common
        actor.user_permissions.set(
            Permission.objects.filter(
                content_type__app_label="accounts", codename__in=("view_user", "assign_access_role")
            )
        )
    else:
        actor = manager
        common_group = Group.objects.get(name="Usuario común")
        if variant == "dual":
            actor.groups.add(common_group)
        else:
            common_group.permissions.add(
                Permission.objects.get(content_type__app_label="audit", codename="view_auditevent")
            )

    actor.refresh_from_db()
    client.force_login(actor)
    response = client.get(reverse("dashboard:control"))
    assert response.status_code == 302
    assert response.headers["Location"] == reverse("dashboard:home")
    assert b'id="recent-activity"' not in response.content
    assert "no-store" in response.headers["Cache-Control"]


def test_overview_rechecks_active_identity_and_session_version(records):
    manager, *_ = records
    manager.refresh_from_db()
    manager_model = type(manager)
    manager_model.objects.filter(pk=manager.pk).update(session_version=manager.session_version + 1)
    assert administration_overview(manager) is None

    manager.refresh_from_db()
    manager_model.objects.filter(pk=manager.pk).update(is_active=False)
    assert administration_overview(manager) is None
