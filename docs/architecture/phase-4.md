# Gestionar usuarios en SecureAccess

La vista **Usuarios** permite buscar, consultar, crear, editar, activar y desactivar cuentas. No ofrece borrado, registro público ni cambio de contraseñas ajenas. Desde la fase 5, la asignación se realiza por separado en [Roles y permisos](phase-5.md).

## Levantar la fase

1. Prepara PostgreSQL local y tu `.env` siguiendo la [guía de base de datos](phase-2.md).
2. Confirma que Django apunta a tu base local mediante la comprobación de la [guía de acceso](phase-3.md).
3. Con el Python del entorno virtual, revisa el plan (`python manage.py migrate --plan`) y aplica las migraciones a tu base local (`python manage.py migrate`). Esta fase añade un campo para invalidar sesiones; no crea cuentas.
4. Usa una cuenta con los permisos descritos abajo. Ejecuta `python manage.py runserver` e ingresa en [127.0.0.1:8000/usuarios/](http://127.0.0.1:8000/usuarios/).

### Habilitar una cuenta gestora en desarrollo

Crea primero una cuenta local normal, por ejemplo `gestor_demo`, con el procedimiento de la [fase 3](phase-3.md). Para configurar un **grupo nuevo** en una base local, ejecuta `python manage.py shell` y pega:

```python
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db import transaction

with transaction.atomic():
    account = get_user_model().objects.get(
        username="gestor_demo", is_staff=False, is_superuser=False, is_active=True
    )
    permissions = list(
        Permission.objects.filter(
            content_type__app_label="accounts",
            content_type__model="user",
            codename__in=("view_user", "add_user", "change_user"),
        )
    )
    if len(permissions) != 3:
        raise RuntimeError("Aplica primero las migraciones.")
    group = Group.objects.create(name="Gestión de usuarios")
    group.permissions.set(permissions)
    account.groups.add(group)
```

No uses `createsuperuser` para este gestor. Si el grupo ya existe, comprueba sus permisos antes de añadirle miembros. Inicia sesión como gestor; debe aparecer **Usuarios** en la navegación. En Windows, puedes usar `.\.venv\Scripts\python.exe` en lugar de `python`.

## Qué permite cada pantalla

| Pantalla | Acción |
| --- | --- |
| **Usuarios** | Buscar por nombre, usuario o correo. Filtrar por estado y recorrer páginas. Los iconos permiten ver, editar o cambiar el estado si tu cuenta tiene permiso. |
| **Nueva cuenta** | Dar de alta una cuenta sin privilegios con una contraseña inicial. No se envían correos automáticamente. |
| **Detalle** | Consultar datos y estado. Si puedes editar, aquí también puedes activar o desactivar. |
| **Editar cuenta** | Actualizar nombre de usuario, nombres, apellidos y correo. No altera contraseña, permisos ni estado. |

Los permisos de Django se aplican en el servidor: `view_user` para consultar, `add_user` junto con `view_user` para crear y `change_user` junto con `view_user` para editar o cambiar el estado. Se excluyen la propia cuenta del gestor, el personal técnico y las cuentas con permisos directos o grupos distintos del grupo **Usuario común** sin permisos. Desactivar no borra la cuenta. Al reactivarla, sus sesiones anteriores no se recuperan: debe iniciar sesión de nuevo.

Para las pruebas con datos ficticios, sigue el procedimiento de PostgreSQL desechable de la [fase 2](phase-2.md).

## Recursos de interfaz

El módulo carga [Bootstrap 5.3.9](https://getbootstrap.com/docs/5.3/getting-started/download/) y cinco SVG de [Bootstrap Icons 1.13.2](https://github.com/twbs/icons/releases/tag/v1.13.2) desde los archivos estáticos del proyecto. Conserva sus licencias MIT en las carpetas de cada paquete. No requiere JavaScript de Bootstrap ni consulta un CDN cuando usas la aplicación.
