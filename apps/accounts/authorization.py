from django.core.exceptions import PermissionDenied

from .models import User


def current_session_actor(session_user, *, lock=True):
    """Reload an active identity whose database version still matches this request."""
    matching = User.objects.filter(
        pk=session_user.pk, is_active=True, session_version=session_user.session_version
    )
    if lock:
        matching = matching.select_for_update()
    actor = matching.first()
    if actor is None:
        raise PermissionDenied
    return actor
