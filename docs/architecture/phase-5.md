# Administrar roles en SecureAccess

| Rol | Acceso |
|---|---|
| **Administrador** | Gestiona cuentas en **Usuarios**. Consulta los roles y cambia su asignación en **Roles y permisos**. No es superusuario de Django. |
| **Usuario común** | Inicia y cierra sesión, consulta **Mi cuenta** y cambia su contraseña. No puede administrar otras cuentas. |

Una cuenta nueva sin grupo se comporta como usuario común. No hay cambio automático para las cuentas antiguas; los grupos ajenos a estos dos roles se conservan.

## Habilitar el primer Administrador

1. Prepara tu base local con la [guía de PostgreSQL](phase-2.md), y verifica la conexión siguiendo la [guía de acceso](phase-3.md).
2. Si aún no tienes una cuenta de prueba normal, créala desde el entorno local con la [guía de acceso](phase-3.md). No uses `createsuperuser` para esta cuenta. Si ya tenías un gestor de la fase 4 en otro grupo, no se transforma automáticamente: elige una cuenta normal sin otros grupos ni permisos directos.
3. Con el Python del entorno virtual, ejecuta los comandos de abajo. Sustituye `nombre_usuario` por la cuenta activa elegida. El comando no crea usuarios, no añade un segundo administrador y no sobrescribe grupos que no coincidan con los permisos esperados.

```powershell
python manage.py migrate --plan
python manage.py migrate
python manage.py preparar_roles --administrador nombre_usuario
python manage.py runserver
```

En Windows puedes usar `.\.venv\Scripts\python.exe` en lugar de `python`. Inicia sesión de nuevo y abre [Roles y permisos](http://127.0.0.1:8000/roles/).

## Cambiar el rol de una cuenta

1. En **Roles y permisos**, busca una cuenta activa y pulsa el icono **Cambiar rol**.
2. Elige **Administrador** o **Usuario común** y guarda. Cuando cambia la asignación, las sesiones anteriores de esa cuenta se invalidan.
3. Los administradores no pueden cambiar su propio rol. Las cuentas técnicas, con permisos directos o con grupos ajenos no son administrables en esta pantalla.

Solo se usan `Group` y `Permission` de Django. La migración de esta fase declara el permiso `accounts.assign_access_role`; Django lo crea al aplicar las migraciones. **Usuario común** no recibe permisos administrativos. El acceso se valida en el servidor; ocultar un enlace por sí solo no concede ni deniega permisos.

Desde la fase 6 puedes consultar los cambios de roles en [Auditoría](phase-6.md). Las pruebas con datos ficticios usan el PostgreSQL desechable de la [fase 2](phase-2.md).
