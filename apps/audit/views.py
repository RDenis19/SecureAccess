from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.http import QueryDict
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from apps.accounts.models import User

from .models import AuditEvent, EventKind
from .services import VIEW_AUDIT


@never_cache
@login_required
@require_safe
@transaction.atomic
def history(request):
    # RBAC changes and deactivation lock this same user row before rotating sessions.
    reader = User.objects.select_for_update().filter(pk=request.user.pk).first()
    if (
        reader is None
        or not reader.is_active
        or reader.is_staff
        or reader.is_superuser
        or reader.session_version != request.user.session_version
        or not reader.has_perm(VIEW_AUDIT)
    ):
        raise PermissionDenied

    kind = request.GET.get("tipo", "")
    entries = AuditEvent.objects.all()
    filters = QueryDict(mutable=True)
    if kind in EventKind.values:
        entries = entries.filter(kind=kind)
        filters["tipo"] = kind
    page = Paginator(entries, 25).get_page(request.GET.get("page"))
    return render(
        request,
        "audit/history.html",
        {"page_obj": page, "kinds": EventKind.choices, "selected": filters.get("tipo"), "filters": filters},
    )
