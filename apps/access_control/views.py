from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from apps.accounts.authorization import current_session_actor
from apps.accounts.models import User
from apps.core.pagination import table_page

from .forms import RoleForm
from .services import (
    ADMIN,
    COMMON,
    ROLE_NAMES,
    assignment_accounts,
    change_role,
    configured_groups,
    require_role_manager,
)

USERNAME_LIMIT = User._meta.get_field("username").max_length


def role_reader(request):
    actor = current_session_actor(request.user)
    groups = configured_groups()
    require_role_manager(actor, groups)
    return actor, groups


@never_cache
@login_required
@require_safe
@transaction.atomic
def role_list(request):
    actor, groups = role_reader(request)
    accounts = assignment_accounts(actor.pk, groups).order_by("username")
    query = request.GET.get("q", "").strip()[:USERNAME_LIMIT]
    filters = QueryDict(mutable=True)
    if query:
        filters["q"] = query
        accounts = accounts.filter(username__icontains=query)
    page = table_page(accounts, request.GET.get("page"))
    return render(
        request,
        "roles/list.html",
        {"page_obj": page, "query": query, "username_limit": USERNAME_LIMIT, "filters": filters},
    )


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def role_change(request, pk):
    form = RoleForm(request.POST) if request.method == "POST" else None
    if form is not None and form.is_valid():
        require_role_manager(request.user, configured_groups())
        # The write service owns the group-first, ordered-account locking sequence.
        changed = change_role(request.user, pk, form.cleaned_data["role"])
        messages.success(
            request,
            "El rol se actualizó. La cuenta debe iniciar sesión de nuevo." if changed else "El rol no cambió.",
        )
        return redirect("roles:list")
    return role_form_page(request, pk, form)


@transaction.atomic
def role_form_page(request, pk, form):
    actor, groups = role_reader(request)
    account = get_object_or_404(assignment_accounts(actor.pk, groups), pk=pk)
    current_role = ADMIN if account.administrator else COMMON
    if form is None:
        form = RoleForm(initial={"role": current_role})
    return render(
        request,
        "roles/form.html",
        {"account": account, "form": form, "current_role": ROLE_NAMES[current_role]},
        status=400 if form.is_bound else 200,
    )
