import os
import re

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.recorder import MigrationRecorder

RUN_POSTGRES_TESTS = os.environ.get("SECUREACCESS_RUN_POSTGRES_TESTS") == "1"
pytestmark = [
    pytest.mark.skipif(not RUN_POSTGRES_TESTS, reason="Requiere PostgreSQL local y activación explícita."),
    pytest.mark.django_db,
]

if RUN_POSTGRES_TESTS:
    if settings.SETTINGS_MODULE != "config.settings.testing":
        raise pytest.UsageError("La integración requiere config.settings.testing.")
    database = settings.DATABASES["default"]
    if database["HOST"] not in {"127.0.0.1", "::1"}:
        raise pytest.UsageError("La integración requiere un PostgreSQL local en 127.0.0.1 o ::1.")
    # An unbounded identifier can be truncated by PostgreSQL before the test runner uses it.
    if not re.fullmatch(r"test_[A-Za-z0-9_]{1,58}", database["TEST"]["NAME"]):
        raise pytest.UsageError("El nombre temporal debe empezar con test_ y tener hasta 63 caracteres ASCII.")


def test_initial_schema_is_applied_in_a_separate_postgresql_database():
    assert connection.vendor == "postgresql"
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database()")
        current_database = cursor.fetchone()[0]
        tables = set(connection.introspection.table_names(cursor))

    assert current_database == settings.DATABASES["default"]["TEST"]["NAME"]
    assert {"accounts_user", "auth_group", "auth_permission", "django_session"} <= tables
    assert "auth_user" not in tables
    assert ("accounts", "0001_initial") in MigrationRecorder(connection).applied_migrations()
    assert not get_user_model().objects.filter(is_superuser=True).exists()


def test_custom_user_can_be_saved_and_read_without_admin_privileges():
    users = get_user_model().objects
    created = users.create_user(username="cuenta_de_prueba")
    saved = users.get(pk=created.pk)

    assert saved.username == "cuenta_de_prueba"
    assert saved.is_active
    assert not saved.is_staff
    assert not saved.is_superuser
    assert not saved.has_usable_password()
