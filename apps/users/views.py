from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import PROFILE_FIELDS, AccountStatusForm, CreateUserForm, EditUserForm
from .services import manageable_accounts, set_account_active


def management_access(*permissions):
    def protect(view):
        permissioned = permission_required(("accounts.view_user", *permissions), raise_exception=True)(view)
        return never_cache(login_required(permissioned))

    return protect


def managed_account(request, pk, *, lock=False):
    accounts = manageable_accounts(request.user)
    if lock:
        accounts = accounts.select_for_update()
    return get_object_or_404(accounts, pk=pk)


@management_access()
@require_safe
def account_list(request):
    query = request.GET.get("q", "").strip()[:120]
    state = request.GET.get("state", "")
    state = state if state in {"active", "inactive"} else ""
    filters = QueryDict(mutable=True)
    accounts = manageable_accounts(request.user).order_by("username")
    if query:
        filters["q"] = query
        accounts = accounts.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
        )
    if state:
        filters["state"] = state
        accounts = accounts.filter(is_active=(state == "active"))
    page = Paginator(accounts, 15).get_page(request.GET.get("page"))
    return render(
        request, "users/list.html", {"page_obj": page, "query": query, "state": state, "filters": filters}
    )


@management_access()
@require_safe
def account_detail(request, pk):
    return render(request, "users/detail.html", {"account": managed_account(request, pk)})


@management_access("accounts.add_user")
@require_http_methods(["GET", "HEAD", "POST"])
def account_create(request):
    form = CreateUserForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        account = form.save()
        messages.success(request, "La cuenta se creó.")
        return redirect("users:detail", pk=account.pk)
    return render(request, "users/form.html", {"form": form, "account": None})


@management_access("accounts.change_user")
@require_http_methods(["GET", "HEAD", "POST"])
def account_edit(request, pk):
    if request.method == "POST":
        with transaction.atomic():
            account = managed_account(request, pk, lock=True)
            form = EditUserForm(request.POST, instance=account)
            if form.is_valid():
                form.save(commit=False).save(update_fields=PROFILE_FIELDS)
                messages.success(request, "Los datos de la cuenta se actualizaron.")
                return redirect("users:detail", pk=account.pk)
    else:
        account = managed_account(request, pk)
        form = EditUserForm(instance=account)
    return render(request, "users/form.html", {"form": form, "account": account})


@management_access("accounts.change_user")
@require_POST
@transaction.atomic
def account_status(request, pk):
    form = AccountStatusForm(request.POST)
    if not form.is_valid():
        return render(
            request,
            "core/notice.html",
            {"title": "Estado no válido", "description": "Vuelve a la lista y elige Activar o Desactivar."},
            status=400,
        )
    account = managed_account(request, pk, lock=True)
    active = form.cleaned_data["action"] == "activate"
    set_account_active(account, active)
    messages.success(request, "La cuenta está activa." if active else "La cuenta está desactivada.")
    return redirect("users:detail", pk=account.pk)
