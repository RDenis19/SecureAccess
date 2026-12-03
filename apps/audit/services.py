from .models import AuditEvent, EventKind

VIEW_AUDIT_GRANT = ("audit", "auditevent", "view_auditevent")
VIEW_AUDIT = "audit.view_auditevent"


def record_event(kind: EventKind, *, actor_id=None, subject_id=None, address=None):
    """Record typed data only, in the caller's transaction when tied to a mutation."""
    return AuditEvent.objects.create(kind=kind, actor_id=actor_id, subject_id=subject_id, address=address)
