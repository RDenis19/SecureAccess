from django.db import transaction
from django.shortcuts import redirect, render
from django.views.generic import TemplateView

from .services import administration_overview


def chart_points(days):
    if not days:
        return ""
    totals = [day["success"] + day["failed"] for day in days]
    maximum = max(1, *totals)
    step = 576 / max(1, len(totals) - 1)
    return " ".join(f"{12 + i * step:.2f},{108 - total * 96 / maximum:.2f}" for i, total in enumerate(totals))


class DashboardView(TemplateView):
    template_name = "dashboard/control.html"

    @transaction.atomic
    def get(self, request, *args, **kwargs):
        # Keep the authorization snapshot locked until the template is rendered.
        overview = administration_overview(request.user)
        if overview is None:
            return redirect("dashboard:home")
        return render(
            request,
            self.template_name,
            {
                "overview": overview,
                "auth_chart_points": chart_points(overview.get("days", ())),
            },
        )
