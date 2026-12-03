from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from apps.accounts.authorization import current_session_actor
from apps.accounts.models import User
from apps.audit.models import EventKind
from apps.audit.services import record_event
from apps.core.pagination import table_page

from .forms import PROFILE_FIELDS, AccountStatusForm, CreateUserForm, EditUserForm
from .services import manageable_accounts, set_account_active


def management_access(*permissions):
    required = ("accounts.view_user", *permissions)

    def protect(view):
        permissioned = permission_required(required, raise_exception=True)(view)

        @wraps(view)
        def guarded(request, *args, **kwargs):
            if request.method in {"GET", "HEAD"}:
                with transaction.atomic():
                    actor = current_session_actor(request.user)
                    if not actor.has_perms(required):
                        raise PermissionDenied
                    return view(request, *args, **kwargs)
            return permissioned(request, *args, **kwargs)

        return never_cache(login_required(guarded))

    return protect


def managed_account(request, pk):
    return get_object_or_404(manageable_accounts(request.user), pk=pk)


def lock_management_access(request, permission, *, target=None):
    # Match the row order used by RBAC; recheck grants after any concurrent role change.
    actor = request.user
    ids = (actor.pk,) if target is None else (actor.pk, target)
    locked = {user.pk: user for user in User.objects.select_for_update().filter(pk__in=ids).order_by("pk")}
    current = locked.get(actor.pk)
    if (
        not current
        or not current.is_active
        or current.session_version != actor.session_version
        or not current.has_perms(("accounts.view_user", permission))
    ):
        raise PermissionDenied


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
    page = table_page(accounts, request.GET.get("page"))
    context = {"page_obj": page, "query": query, "state": state, "filters": filters}
    if request.user.has_perm("accounts.add_user"):
        context["create_form"] = CreateUserForm()
    return render(request, "users/list.html", context)


@management_access()
@require_safe
def account_detail(request, pk):
    return render(request, "users/detail.html", {"account": managed_account(request, pk)})


@sensitive_post_parameters("password1", "password2")
@management_access("accounts.add_user")
@require_http_methods(["GET", "HEAD", "POST"])
def account_create(request):
    form = CreateUserForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            lock_management_access(request, "accounts.add_user")
            account = form.save()
            record_event(EventKind.USER_CREATED, actor_id=request.user.pk, subject_id=account.pk)
        messages.success(request, "La cuenta se creó.")
        return redirect("users:detail", pk=account.pk)
    return render(request, "users/form.html", {"form": form, "account": None})


@management_access("accounts.change_user")
@require_http_methods(["GET", "HEAD", "POST"])
def account_edit(request, pk):
    if request.method == "POST":
        with transaction.atomic():
            lock_management_access(request, "accounts.change_user", target=pk)
            account = managed_account(request, pk)
            form = EditUserForm(request.POST, instance=account)
            if form.is_valid():
                form.save(commit=False).save(update_fields=PROFILE_FIELDS)
                if form.has_changed():
                    record_event(EventKind.USER_UPDATED, actor_id=request.user.pk, subject_id=account.pk)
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
    lock_management_access(request, "accounts.change_user", target=pk)
    account = managed_account(request, pk)
    active = form.cleaned_data["action"] == "activate"
    if set_account_active(account, active):
        kind = EventKind.USER_ACTIVATED if active else EventKind.USER_DEACTIVATED
        record_event(kind, actor_id=request.user.pk, subject_id=account.pk)
    messages.success(request, "La cuenta está activa." if active else "La cuenta está desactivada.")
    return redirect("users:detail", pk=account.pk)
