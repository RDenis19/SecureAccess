from django.db import migrations

# Freeze the published Phase 5 policy. Customized groups are not modified.
PHASE_FIVE = {
    ("accounts", "user", "view_user"),
    ("accounts", "user", "add_user"),
    ("accounts", "user", "change_user"),
    ("accounts", "user", "assign_access_role"),
}
AUDIT_VIEW = ("audit", "auditevent", "view_auditevent")


def administrator(apps, alias):
    return apps.get_model("auth", "Group").objects.using(alias).filter(name="Administrador").first()


def signature(group, alias):
    return set(
        group.permissions.using(alias).values_list("content_type__app_label", "content_type__model", "codename")
    )


def grant_audit_view(apps, schema_editor):
    alias = schema_editor.connection.alias
    group = administrator(apps, alias)
    if group is None or signature(group, alias) != PHASE_FIVE:
        return
    app, model, codename = AUDIT_VIEW
    content_type, _ = (
        apps.get_model("contenttypes", "ContentType")
        .objects.using(alias)
        .get_or_create(app_label=app, model=model)
    )
    permission, _ = (
        apps.get_model("auth", "Permission")
        .objects.using(alias)
        .get_or_create(
            content_type=content_type, codename=codename, defaults={"name": "Can view evento de auditoría"}
        )
    )
    group.permissions.add(permission)


def revoke_audit_view(apps, schema_editor):
    alias = schema_editor.connection.alias
    group = administrator(apps, alias)
    if group is None or signature(group, alias) != PHASE_FIVE | {AUDIT_VIEW}:
        return
    app, model, codename = AUDIT_VIEW
    permission = group.permissions.using(alias).get(
        content_type__app_label=app, content_type__model=model, codename=codename
    )
    group.permissions.remove(permission)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0003_user_role_permission"),
        ("audit", "0001_initial"),
    ]
    operations = [migrations.RunPython(grant_audit_view, revoke_audit_view)]
