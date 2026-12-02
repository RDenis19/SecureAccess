# Configurar PostgreSQL y aplicar las migraciones iniciales

La fase 2 versiona el esquema de `accounts.User`. Usa PostgreSQL nativo y Psycopg 3, sin Docker. El inicio de sesión, la asignación de roles y la auditoría quedan para fases posteriores.

## 1. Crear la base de desarrollo

Instala PostgreSQL 16 de forma nativa si todavía no lo tienes. Abre `psql` como administrador **solo en tu instancia local**. En Windows puedes usar `psql -h 127.0.0.1 -U postgres -d postgres`; en Linux, si la instalación usa autenticación local del sistema, usa `sudo -u postgres psql -d postgres`. Ejecuta estas instrucciones una sola vez para una base nueva:

```sql
CREATE ROLE secureaccess_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
\password secureaccess_app
CREATE DATABASE secureaccess_dev OWNER secureaccess_app;
```

Completa tu `.env` según el [README](../../README.md), con la cuenta y contraseña que acabas de configurar. No guardes esos valores en Git. Antes de aplicar cambios, verifica que la conexión sea con la base local nueva:

```bash
psql -h 127.0.0.1 -U secureaccess_app -d secureaccess_dev -c "SELECT current_database(), current_user;"
```

Revisa que la consulta muestre `secureaccess_dev` y `secureaccess_app`. Con el Python del entorno virtual, comprueba el esquema y lee el plan. Si el destino y el plan son los esperados, aplica la migración:

```bash
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
python manage.py migrate
python manage.py showmigrations accounts
```

Al final, Django debe mostrar `[X] 0001_initial` en `accounts`. No uses estos pasos para migrar una base de Umbral ni una base de producción.

## 2. Probar el esquema en una base desechable

Las pruebas rápidas (`python -m pytest -q`) no abren conexiones. La integración es explícita y usa otra cuenta. Si vas a ejecutarla, en tu PostgreSQL local crea una cuenta de pruebas con capacidad de crear bases, sin privilegios de superusuario. No otorgues ese permiso a la cuenta de desarrollo.

```sql
CREATE ROLE secureaccess_test LOGIN CREATEDB NOSUPERUSER NOCREATEROLE;
\password secureaccess_test
CREATE DATABASE secureaccess_tests OWNER secureaccess_test;
```

`secureaccess_tests` identifica la conexión de pruebas. Django crea, migra y elimina **otra base**, cuyo nombre empieza por `test_`. Usa solo una instancia de desarrollo o desechable. Los comandos de abajo generan un nombre nuevo para no reutilizar una base que ya exista. La integración solo admite `config.settings.testing` y una IP de bucle local (`127.0.0.1` o `::1`). No exportes credenciales en archivos versionados.

Estos ejemplos usan PostgreSQL en `127.0.0.1:5432`:

**Windows (PowerShell):**

```powershell
$env:SECUREACCESS_TEST_DB_PASSWORD = [pscredential]::new(
    'secureaccess_test', (Read-Host 'Contraseña de la cuenta de pruebas' -AsSecureString)
).GetNetworkCredential().Password
$env:SECUREACCESS_TEST_DB_RUN_NAME = 'test_secureaccess_' + [guid]::NewGuid().ToString('N')
$env:SECUREACCESS_RUN_POSTGRES_TESTS = '1'
try {
    .\.venv\Scripts\python.exe -m pytest -q tests/integration
} finally {
    Remove-Item Env:SECUREACCESS_TEST_DB_PASSWORD, Env:SECUREACCESS_RUN_POSTGRES_TESTS, Env:SECUREACCESS_TEST_DB_RUN_NAME
}
```

**Linux (Bash):**

```bash
read -rs -p 'Contraseña de la cuenta de pruebas: ' prueba
printf '\n'
base_prueba="test_secureaccess_$(.venv/bin/python -c 'from uuid import uuid4; print(uuid4().hex)')"
SECUREACCESS_TEST_DB_PASSWORD="$prueba" SECUREACCESS_TEST_DB_RUN_NAME="$base_prueba" \
  SECUREACCESS_RUN_POSTGRES_TESTS=1 .venv/bin/python -m pytest -q tests/integration
unset prueba base_prueba
```

Si tu instalación usa otros valores, configura `SECUREACCESS_TEST_DB_HOST`, `SECUREACCESS_TEST_DB_PORT`, `SECUREACCESS_TEST_DB_NAME`, `SECUREACCESS_TEST_DB_USER` o `SECUREACCESS_TEST_DB_RUN_NAME` en la terminal. Si eliges el nombre temporal a mano, debe empezar por `test_`, usar letras ASCII, números o guiones bajos y ocupar como máximo 63 caracteres. Usa un nombre libre: nunca reutilices el de conexión de pruebas, el de desarrollo ni otra base que quieras conservar. En integración continua, un ejecutor de Ubuntu levanta su propio PostgreSQL con una contraseña generada para esa ejecución.

## Qué queda en la base

| Área | Decisión |
|---|---|
| Cuentas | `accounts_user` se crea con la primera migración de `accounts`. El nombre de usuario es único; no se inserta ningún usuario ni contraseña. |
| Grupos y permisos | Se reutilizan `auth_group`, `auth_permission` y las relaciones nativas. No hay tablas paralelas de roles. |
| Sesiones | Django prepara `django_session`. Los flujos de inicio y cierre de sesión se implementarán en la fase 3. |

Referencias: [modelo de usuario propio](https://docs.djangoproject.com/en/5.2/topics/auth/customizing/#using-a-custom-user-model-when-starting-a-project) y [bases de datos de prueba](https://docs.djangoproject.com/en/5.2/topics/testing/overview/#the-test-database) en Django 5.2.
