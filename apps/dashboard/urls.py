from django.contrib.auth.decorators import login_required
from django.urls import path
from django.views.decorators.cache import never_cache

from .views import DashboardView

app_name = "dashboard"
home = never_cache(login_required(DashboardView.as_view()))
urlpatterns = [path("", home, name="home")]
