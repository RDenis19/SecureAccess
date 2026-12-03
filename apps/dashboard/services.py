from datetime import datetime, time, timedelta

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.access_control.services import ROLE_MANAGER_PERMISSIONS, configured_groups, require_role_manager
from apps.accounts.authorization import current_session_actor
from apps.audit.models import AuditEvent, EventKind
from apps.audit.services import VIEW_AUDIT
from apps.users.services import manageable_accounts


@transaction.atomic
def administration_overview(session_user):
    if (
        session_user.is_staff
        or session_user.is_superuser
        or not session_user.has_perms(ROLE_MANAGER_PERMISSIONS)
    ):
        return None

    # Materialize the overview under the same actor lock used by administrative reads.
    try:
        actor = current_session_actor(session_user)
        groups = configured_groups()
        require_role_manager(actor, groups)
    except PermissionDenied:
        return None

    accounts = manageable_accounts(actor).aggregate(
        total=Count("pk"),
        active=Count("pk", filter=Q(is_active=True)),
        inactive=Count("pk", filter=Q(is_active=False)),
    )
    overview = {"accounts": accounts, "role_count": len(groups)}
    if actor.has_perm(VIEW_AUDIT):
        overview.update(_audit_overview())
    return overview


def _audit_overview():
    now = timezone.now()
    zone = timezone.get_current_timezone()
    today = timezone.localtime(now, zone).date()
    dates = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    start = timezone.make_aware(datetime.combine(dates[0], time.min), zone)
    rows = (
        AuditEvent.objects.filter(
            kind__in=(EventKind.LOGIN_SUCCEEDED, EventKind.LOGIN_FAILED),
            occurred_at__gte=start,
            occurred_at__lte=now,
        )
        .order_by()
        .annotate(day=TruncDate("occurred_at", tzinfo=zone))
        .values("day")
        .annotate(
            success=Count("pk", filter=Q(kind=EventKind.LOGIN_SUCCEEDED)),
            failed=Count("pk", filter=Q(kind=EventKind.LOGIN_FAILED)),
        )
    )
    counts = {row["day"]: row for row in rows}
    days = [{"day": day, **counts.get(day, {"success": 0, "failed": 0})} for day in dates]
    recent = AuditEvent.objects.select_related("actor").only("kind", "occurred_at", "actor__username")[:6]
    return {
        "failed_count": sum(day["failed"] for day in days),
        "days": days,
        "activity_max": max(1, *(max(day["success"], day["failed"]) for day in days)),
        "has_activity": bool(counts),
        "recent_events": list(recent),
    }
