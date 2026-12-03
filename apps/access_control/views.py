from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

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


@never_cache
@login_required
@require_safe
def role_list(request):
    groups = configured_groups()
    require_role_manager(request.user, groups)
    accounts = assignment_accounts(request.user.pk, groups).order_by("username")
    query = request.GET.get("q", "").strip()[:120]
    if query:
        accounts = accounts.filter(username__icontains=query)
    page = Paginator(accounts, 15).get_page(request.GET.get("page"))
    return render(request, "roles/list.html", {"page_obj": page, "query": query})


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def role_change(request, pk):
    groups = configured_groups()
    require_role_manager(request.user, groups)
    account = get_object_or_404(assignment_accounts(request.user.pk, groups), pk=pk)
    current_role = ADMIN if account.administrator else COMMON
    form = RoleForm(request.POST if request.method == "POST" else None, initial={"role": current_role})
    if request.method == "POST" and form.is_valid():
        changed = change_role(request.user, pk, form.cleaned_data["role"])
        messages.success(
            request,
            "El rol se actualizó. La cuenta debe iniciar sesión de nuevo." if changed else "El rol no cambió.",
        )
        return redirect("roles:list")
    return render(
        request,
        "roles/form.html",
        {"account": account, "form": form, "current_role": ROLE_NAMES[current_role]},
        status=400 if form.is_bound else 200,
    )
