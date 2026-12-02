# Arquitectura de SecureAccess: fase 1

La aplicación es un monolito modular Django. Umbral sigue siendo un proyecto independiente: SecureAccess no usa sus cuentas, sus sesiones ni su base SQLite.

**Flujo:** navegador → URLs y middleware de Django → vista, formulario y plantilla → servicios cuando una operación tiene reglas de negocio → Django ORM y PostgreSQL. Las consultas sencillas no necesitan repositorios adicionales.

| Módulo | Responsabilidad | Estado en esta fase |
|---|---|---|
| `accounts` | Identidad, autenticación y sesiones. | Modelo `User` basado en `AbstractUser` y registro interno en el admin; sin ruta administrativa expuesta. |
| `users` | Gestionar cuentas. | Módulo preparado, sin operaciones. |
| `access_control` | Permisos con `Group` y `Permission`, más una política por recurso. | Módulo preparado; no duplica roles ni permisos. |
| `audit` | Eventos de acceso y administración. | Módulo preparado; no registra datos todavía. |
| `dashboard` | Paneles según el rol. | Módulo preparado, sin panel. |
| `core` | Páginas y utilidades compartidas. | Portada de comprobación en español. |

## Decisiones de configuración

- **Modelo primero:** `AUTH_USER_MODEL` ya apunta a `accounts.User`. En la fase 2 se revisará y se generará como parte de la primera migración de su app. No se ha ejecutado ninguna migración.
- **Entornos separados:** desarrollo lee `.env` sin sobrescribir las variables del proceso. Pruebas usa el prefijo `SECUREACCESS_TEST_DB_` y una base temporal cuyo nombre comienza con `test_`. Producción no carga `.env` y exige clave y hosts explícitos; configura cookies seguras y redirección HTTPS.
- **Seguridad desde el arranque:** CSRF, autoescape de plantillas, sesiones en base de datos y protección de iframes. El rol Administrador del sistema no equivale al superusuario de Django. Argon2, Axes, Bootstrap e iconos se incorporarán cuando se implementen sus respectivas funciones.
- **Verificación inicial:** CI comprueba Django, las reglas de configuración y el lint. No usa PostgreSQL todavía porque ninguna de las pruebas iniciales toca la base. PostgreSQL nativo, datos sintéticos y pruebas de integración se conectarán en la fase 2; Bandit y pip-audit quedan configurados como dependencias de verificación para la fase 7.

Referencias: [Django: modelo de usuario](https://docs.djangoproject.com/en/5.2/topics/auth/customizing/#using-a-custom-user-model-when-starting-a-project), [Django: configuración de producción](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).
