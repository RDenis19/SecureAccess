# Consultar la auditoría de SecureAccess

**Auditoría** muestra los accesos y los cambios administrativos del más reciente al más antiguo. Es de solo lectura y requiere un permiso específico.

## Activarla en desarrollo

1. Confirma que el proyecto apunta a tu base local siguiendo la [guía de PostgreSQL](phase-2.md).
2. Con el entorno virtual activo, ejecuta estos comandos desde el proyecto:

```powershell
python manage.py migrate --plan
python manage.py migrate
python manage.py runserver
```

3. Inicia sesión con una cuenta habilitada y abre [Auditoría](http://127.0.0.1:8000/auditoria/). Si no existe un administrador, usa la [guía de roles y permisos](phase-5.md) para habilitarlo.

La migración añade `view_auditevent` al grupo **Administrador** solo si conserva exactamente los permisos de la fase 5. No modifica grupos personalizados ni inventa eventos anteriores. Si administras permisos personalizados, asígnalos deliberadamente desde un entorno de confianza: el nombre del grupo por sí solo no concede acceso.

## Qué registra

| Evento | Datos registrados |
|---|---|
| Inicio de sesión correcto | Fecha, ID de la cuenta y dirección del par de red si está disponible. |
| Inicio de sesión fallido | Fecha y dirección del par de red si está disponible. No se guarda el nombre enviado. |
| Cambio de contraseña | Fecha e ID de la cuenta, nunca valores de la contraseña. |
| Alta, edición, activación o desactivación | Fecha, ID del gestor e ID de la cuenta afectada. No se copian los datos editados. |
| Asignación o retiro del rol Administrador | Fecha, cuenta afectada e ID del gestor si la acción ocurrió desde la interfaz. El alta inicial por consola no tiene actor web. |

La bitácora nunca guarda contraseñas, tokens, identificadores de sesión, cuerpos de petición ni cabeceras de reenvío. Un cambio administrativo y su evento se guardan en la misma transacción. Si falla el registro, no se confirma el cambio.

Si solo falla el registro de un intento de inicio de sesión, el resultado de la autenticación no cambia. El servidor emite un aviso sin datos del intento; esa entrada no aparecerá en la bitácora.

La pantalla no permite editar, borrar ni exportar eventos, y el servidor impide almacenar la respuesta en caché. No se activa una purga automática. Define el acceso y la retención en la operación de la base según las necesidades del proyecto; una IP no identifica necesariamente a una persona.

**Si reviertes el permiso de auditoría:** revisa los permisos del grupo **Administrador** antes y después. La reversión identifica al grupo por su conjunto actual de permisos, no por el origen del permiso. Si otorgaste `view_auditevent` manualmente y el grupo coincide con ese conjunto, la reversión también puede retirarlo. En ese caso, un operador autorizado debe verificar si corresponde restaurarlo.
