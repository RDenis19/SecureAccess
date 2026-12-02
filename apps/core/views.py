from django.shortcuts import render
from django.views.decorators.cache import never_cache


@never_cache
def csrf_failure(request, reason=""):
    return render(
        request,
        "core/notice.html",
        {
            "title": "Formulario vencido",
            "description": "Vuelve a abrir la página y completa el formulario de nuevo.",
        },
        status=403,
    )
