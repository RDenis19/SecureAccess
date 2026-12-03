# Pruebas funcionales y de seguridad

La fase 8 comprueba los controles de SecureAccess con cuentas ficticias y una base PostgreSQL desechable. Las pruebas atraviesan las vistas de Django, sus formularios, el middleware y la base; no usan un sitio externo ni una base de producción.

## Casos que deben pasar

La [suite de recorridos](../../tests/integration/test_phase8_journeys.py) cubre los cinco casos académicos y dos comprobaciones adicionales del sistema. Los casos de sesión, permisos y escritura se priorizan porque un fallo puede exponer datos o dejar cambios no autorizados.

| Caso | Situación y acción | Resultado esperado |
|---|---|---|
| SEC-01 · Autenticación correcta | Inicia sesión con una cuenta ficticia activa y su contraseña correcta. | El Administrador llega a **Inicio**; el Usuario común llega a **Mi cuenta** sin acceder al tablero administrativo. La sesión autenticada se guarda en PostgreSQL. La contraseña está almacenada con Argon2. |
| SEC-02 · Autenticación incorrecta | Desde una sesión nueva, intenta iniciar sesión una vez con una contraseña incorrecta. | Mensaje genérico, sin sesión autenticada; el panel sigue protegido y el evento de fallo no identifica al actor. |
| SEC-03 · Acceso no autorizado | Inicia sesión como usuario común y abre Usuarios, Roles y Auditoría. | El panel propio funciona. Las tres vistas devuelven 403 y no aparecen como enlaces en el panel. |
| SEC-04 · Validación de entradas | Como Administrador, envía el alta sin token CSRF y, en otro caso, con confirmación de contraseña distinta. | El primer envío devuelve 403 y el segundo muestra error de validación. Ninguno crea una cuenta ni un evento de alta. |
| SEC-05 · Invalidación al salir | Con sesión activa, usa **Cerrar sesión** y vuelve a abrir **Mi cuenta**. | Se elimina la sesión anterior de PostgreSQL, caduca la cookie y el panel vuelve a pedir inicio de sesión. |
| FUN-01 · Gestión y auditoría | Como Administrador, crea, edita, desactiva, reactiva y asigna el rol a otra cuenta ficticia. | Se guardan los estados correctos. Los cinco cambios aparecen en la bitácora con sus cuentas de origen y destino; asignar el rol no convierte la cuenta en superusuario de Django. |
| CFG-01 · Configuración HTTPS | Aplica los indicadores de producción en el cliente de pruebas y abre el acceso con una petición HTTP y otra HTTPS simulada. | HTTP redirige a HTTPS. Con HTTPS, las cookies de sesión y CSRF llevan `Secure`; la sesión también lleva `HttpOnly` y `SameSite=Lax`. |

## Cómo repetirlas

1. Prepara el entorno virtual y una base local desechable según la [guía de PostgreSQL](phase-2.md). Confirma que la dirección sea `127.0.0.1` y que la base de ejecución de pruebas tenga un nombre separado que empiece con `test_`.
2. Activa exclusivamente la configuración de pruebas. Ejecuta primero los recorridos de esta fase y luego la suite completa:

```powershell
$env:DJANGO_SETTINGS_MODULE = "config.settings.testing"
$env:SECUREACCESS_RUN_POSTGRES_TESTS = "1"
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pytest -q tests/integration/test_phase8_journeys.py
python -m pytest -q
```

3. Confirma que los siete casos dirigidos y la suite completa terminen sin fallos ni omisiones. Si aparece `skipped`, comprueba la configuración: una prueba omitida no cuenta como comprobada.

Las cuentas, contraseñas y eventos se generan solo para el ensayo. Django crea la base de pruebas separada y la elimina al terminar. El entorno de pruebas no aplica migraciones a la base del sistema.

## Resultado histórico de la fase 8

La ejecución local usó PostgreSQL 16.16, Django Axes y Argon2 con datos ficticios. Pasaron **7 de 7 recorridos dirigidos** y **87 de 87 pruebas en total**, sin omisiones. Django no encontró problemas de configuración ni migraciones pendientes de generar; Ruff también pasó. Se eliminó la base de pruebas y se detuvo PostgreSQL.

## Verificación de esta rama

El 3 de diciembre de 2026, la suite completa pasó con **118 pruebas**, sin omisiones, sobre PostgreSQL 16.16 desechable. También pasaron Ruff, la comprobación de Django y el chequeo de migraciones. No se usó la base de desarrollo.

## Límites

El cliente de Django comprueba los contratos de la aplicación, no un navegador real, un certificado TLS desplegado ni un proxy. La suite existente cubre también el límite configurado de Axes, los cambios de rol y la auditoría de cambios. Estos resultados no miden latencia ni cubren todos los límites de Unicode del navegador. Para las tres correcciones previas, consulta la [revisión de la fase 7](phase-7.md).
