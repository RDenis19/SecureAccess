# Revisión de código de SecureAccess

La fase 7 corrige los hallazgos pendientes de la revisión anterior. No añade permisos ni modifica las migraciones.

| Hallazgo | Corrección | Comprobación de regresión |
|---|---|---|
| Una petición iniciada antes de un cambio de rol podía conservar una identidad anterior al consultar pantallas de gestión. | Roles, Usuarios y Auditoría vuelven a cargar la cuenta activa y comparan la versión de su sesión antes de consultar datos. Las escrituras conservan su orden de bloqueo anterior. | Una petición con versión antigua queda denegada; una cuenta autorizada sigue consultando y los cambios de rol concurrentes conservan un administrador. |
| El menú podía anunciar **Roles y permisos** a una cuenta con permisos directos que el servidor no reconocía como gestor de roles. | El menú consulta la misma política de grupos que usa la vista. El servidor sigue siendo quien decide el acceso. | La cuenta con permisos directos no ve el enlace ni entra; el Administrador válido sí. |
| Buscar un nombre de usuario largo podía mostrar dos cuentas que solo se distinguen al final. | El formulario y la búsqueda de Roles usan la longitud del modelo de usuario, sin recortar nombres válidos. | Dos usuarios que comparten un prefijo de 149 caracteres se distinguen al buscar el nombre completo. |

## Volver a comprobar

Usa una base PostgreSQL desechable siguiendo la [guía de pruebas con PostgreSQL](phase-2.md). Las pruebas nuevas están en `tests/integration/test_roles.py`; los controles de Auditoría y de cambios de rol siguen cubiertos por la suite existente.

```powershell
python manage.py check --settings=config.settings.testing
python -m pytest -q
```

Activa la suite de integración como indica la guía de PostgreSQL para ejecutar todos los casos; sin esa activación, pytest omite las pruebas de base.

También se corrigió la ruta del entorno virtual en Windows. Antes de revertir una migración, lee el [aviso sobre permisos manuales de auditoría](phase-6.md#qué-registra). La revisión no incluyó pruebas contra servicios remotos ni sustituye la fase de pruebas de seguridad.
