from django.contrib.auth.forms import AuthenticationForm


class SignInForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "El usuario o la contraseña no son correctos.",
        "inactive": "El usuario o la contraseña no son correctos.",
    }
