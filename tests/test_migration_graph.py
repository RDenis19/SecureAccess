from django.contrib.auth import get_user_model
from django.db.migrations.loader import MigrationLoader


def test_first_accounts_migration_defines_the_configured_user():
    # With no connection, the loader checks the versioned graph without touching a database.
    loader = MigrationLoader(None)
    initial = ("accounts", "0001_initial")
    assert loader.graph.root_nodes("accounts") == [initial], "Falta la migración inicial de accounts."
    assert loader.get_migration(*initial).initial is True

    user = get_user_model()
    historical = loader.project_state([initial]).apps.get_model(user._meta.label)
    assert historical._meta.db_table == "accounts_user"
    assert historical._meta.get_field("username").unique
    assert historical._meta.get_field("groups").related_model._meta.label == "auth.Group"
    assert historical._meta.get_field("user_permissions").related_model._meta.label == "auth.Permission"


def test_admin_migration_depends_on_custom_user():
    loader = MigrationLoader(None)
    assert ("accounts", "0001_initial") in loader.graph.forwards_plan(("admin", "0001_initial"))
