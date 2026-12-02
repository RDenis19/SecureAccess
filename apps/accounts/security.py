from ipaddress import ip_address

from django.shortcuts import render
from django.views.decorators.cache import never_cache


def client_ip_address(request):
    """Use the socket peer, not client-supplied forwarding headers."""
    try:
        return str(ip_address(request.META.get("REMOTE_ADDR", "")))
    except ValueError:
        return None


@never_cache
def lockout_response(request, original_response=None, credentials=None):
    return render(
        request,
        "core/notice.html",
        {
            "title": "Demasiados intentos",
            "description": "El acceso está limitado temporalmente. Espera unos minutos y vuelve a intentarlo.",
        },
        status=429,
    )
