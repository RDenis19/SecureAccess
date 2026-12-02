from django.urls import include, path

urlpatterns = [
    path("cuentas/", include("apps.accounts.urls")),
    path("panel/", include("apps.dashboard.urls")),
    path("", include("apps.core.urls")),
]
