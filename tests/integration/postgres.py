import os
import re

import pytest
from django.conf import settings


def postgres_markers():
    enabled = os.environ.get("SECUREACCESS_RUN_POSTGRES_TESTS") == "1"
    if enabled:
        if settings.SETTINGS_MODULE != "config.settings.testing":
            raise pytest.UsageError("La integración requiere config.settings.testing.")
        database = settings.DATABASES["default"]
        if database["HOST"] not in {"127.0.0.1", "::1"}:
            raise pytest.UsageError("La integración requiere un PostgreSQL local en 127.0.0.1 o ::1.")
        # An unbounded identifier can be truncated by PostgreSQL before the test runner uses it.
        if not re.fullmatch(r"test_[A-Za-z0-9_]{1,58}", database["TEST"]["NAME"]):
            raise pytest.UsageError(
                "El nombre temporal debe empezar con test_ y tener hasta 63 caracteres ASCII."
            )

    return [
        pytest.mark.skipif(not enabled, reason="Requiere PostgreSQL local y activación explícita."),
        pytest.mark.django_db,
    ]
