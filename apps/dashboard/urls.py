from django.contrib.auth.decorators import login_required
from django.urls import path
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView

from .views import DashboardView

app_name = "dashboard"
home = never_cache(login_required(TemplateView.as_view(template_name="dashboard/home.html")))
control = never_cache(login_required(DashboardView.as_view()))
urlpatterns = [path("", home, name="home"), path("inicio/", control, name="control")]
