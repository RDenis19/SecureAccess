from django.contrib import messages
from django.contrib.auth.views import PasswordChangeView
from django.db import transaction
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from apps.audit.models import EventKind
from apps.audit.services import record_event


@method_decorator(never_cache, name="dispatch")
class ChangePasswordView(PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("dashboard:home")

    @transaction.atomic
    def form_valid(self, form):
        response = super().form_valid(form)
        record_event(EventKind.PASSWORD_CHANGED, actor_id=self.request.user.pk)
        messages.success(self.request, "Tu contraseña se actualizó.")
        return response
