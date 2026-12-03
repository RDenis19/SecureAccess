from django.conf import settings
from django.shortcuts import redirect
from django.urls import path
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

app_name = "core"


@never_cache
@require_safe
def home(request):
    return redirect(settings.LOGIN_REDIRECT_URL if request.user.is_authenticated else settings.LOGIN_URL)


urlpatterns = [path("", home, name="home")]
