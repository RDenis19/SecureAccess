from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from .forms import SignInForm
from .views import ChangePasswordView

app_name = "accounts"
urlpatterns = [
    path(
        "iniciar-sesion/",
        LoginView.as_view(
            template_name="accounts/login.html", form_class=SignInForm, next_page="dashboard:control"
        ),
        name="login",
    ),
    path("cerrar-sesion/", LogoutView.as_view(), name="logout"),
    path("cambiar-contrasena/", ChangePasswordView.as_view(), name="password_change"),
]
