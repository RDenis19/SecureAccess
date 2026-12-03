from django.urls import include, path

urlpatterns = [
    path("cuentas/", include("apps.accounts.urls")),
    path("panel/", include("apps.dashboard.urls")),
    path("usuarios/", include("apps.users.urls")),
    path("roles/", include("apps.access_control.urls")),
    path("auditoria/", include("apps.audit.urls")),
    path("", include("apps.core.urls")),
]
