from django.db import transaction
from django.views.generic import TemplateView

from .services import administration_overview


class DashboardView(TemplateView):
    template_name = "dashboard/home.html"

    @transaction.atomic
    def get(self, request, *args, **kwargs):
        # Keep the authorization snapshot locked until the template is rendered.
        return super().get(request, *args, **kwargs).render()

    def get_context_data(self, **kwargs):
        return {
            **super().get_context_data(**kwargs),
            "overview": administration_overview(self.request.user),
        }
