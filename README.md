# IdentiCore

IdentiCore es una aplicación web académica en español para gestionar **cuentas, roles y permisos** y consultar una **bitácora de auditoría**. Todas las pantallas funcionan en un solo servidor Django; PostgreSQL guarda las cuentas, sesiones, permisos y eventos.

- [Instalar y levantar el proyecto](#instalar-y-levantar-el-proyecto)
- [Pantallas y permisos](#pantallas-y-permisos)
- [Recorrido para revisar el sistema](#recorrido-para-revisar-el-sistema)
- [Pruebas, arquitectura y guías](#pruebas-arquitectura-y-guías)

## Instalar y levantar el proyecto

Al terminar, tendrás **una copia local del sistema**, tu propia base PostgreSQL y un administrador para entrar en [http://127.0.0.1:8000/](http://127.0.0.1:8000/). No necesitas una copia de la base ni la contraseña de otro compañero.

Los comandos son para **Windows con PowerShell**. Necesitas **Git**, **Python 3.12**, **PostgreSQL 16** instalado de forma nativa y acceso al repositorio privado en GitHub. No necesitas Docker, Node.js ni un servidor aparte para el frontend. Si `py -3.12` no se reconoce, ejecuta `py -0p` para comprobar que Python 3.12 está registrado; si no aparece, instálalo antes de continuar.

### 1. Clonar `main` e instalar dependencias

Primero acepta la invitación al repositorio privado en GitHub. En **PowerShell**, comprueba que `git --version` y `py -3.12 --version` funcionan y ejecuta:

```powershell
git clone --branch main https://github.com/RDenis19/SecureAccess.git IdentiCore
Set-Location IdentiCore
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements/development.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Si ya clonaste el repositorio, abre PowerShell en la carpeta que contiene `manage.py` y comienza en `py -3.12`. En Linux, crea el entorno con `python3.12 -m venv .venv`, usa `.venv/bin/python` para los comandos de Python y copia `.env.example` a `.env` si este último no existe.

### 2. Crear la base local y completar `.env`

En **PowerShell**, con el servicio PostgreSQL iniciado, abre la consola de la base local:

```powershell
psql -h 127.0.0.1 -p 5432 -U postgres -d postgres
```

La contraseña que pide aquí es la del administrador de PostgreSQL, configurada al instalarlo. Si `psql` no está en el `PATH`, usa **SQL Shell (psql)** del instalador de PostgreSQL y conéctate al servidor local con la cuenta administradora. En el prompt de PostgreSQL (`postgres=#`), ejecuta esto **una sola vez** para una instalación nueva:

```sql
CREATE ROLE secureaccess_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
\password secureaccess_app
CREATE DATABASE secureaccess_dev OWNER secureaccess_app;
\q
```

De vuelta en PowerShell, abre `.env` con `notepad .env` y completa estos valores. Los cuatro datos de conexión deben coincidir con tu instalación local:

| Variable | Valor local |
| --- | --- |
| `SECUREACCESS_SECRET_KEY` | La clave privada generada en el paso 1. |
| `SECUREACCESS_DB_PASSWORD` | La contraseña que elegiste con `\password secureaccess_app`. |
| `SECUREACCESS_DB_NAME` / `SECUREACCESS_DB_USER` | `secureaccess_dev` / `secureaccess_app`. |
| `SECUREACCESS_DB_HOST` / `SECUREACCESS_DB_PORT` | `127.0.0.1` / `5432`. |

**No subas ni compartas `.env`.** La contraseña de PostgreSQL y la contraseña para entrar a IdentiCore son distintas.


### 3. Verificar la conexión y aplicar migraciones

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py shell -c "from django.db import connection; c=connection.cursor(); c.execute('SELECT current_database(), current_user'); print(*c.fetchone())"
.\.venv\Scripts\python.exe manage.py migrate --plan
```

Con los valores de ejemplo, la consulta debe mostrar `secureaccess_dev secureaccess_app`. Si confirma que estás en tu base de desarrollo, aplica las migraciones. Si la base ya contiene datos, haz un respaldo antes.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
```

### 4. Crear el primer Administrador e iniciar Django

Si ya tienes un **Administrador de IdentiCore**, omite la creación y la asignación del rol. En una instalación nueva, abre la consola de Django:

```powershell
.\.venv\Scripts\python.exe manage.py shell
```

Pega el bloque siguiente en esa consola. La contraseña se pide sin mostrarla y debe cumplir las reglas de Django. Si la validación falla, la función no guarda la cuenta; ejecuta `crear_gestor()` de nuevo y elige otra contraseña. Escribe `exit()` solo después de crearla.

```python
from getpass import getpass
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

def crear_gestor():
    cuenta = get_user_model()(username="gestor_demo")
    clave = getpass("Contraseña local del gestor: ")
    validate_password(clave, cuenta)
    cuenta.set_password(clave)
    cuenta.save()

crear_gestor()
```

De vuelta en PowerShell, asigna el rol al usuario nuevo y arranca el servidor:

```powershell
.\.venv\Scripts\python.exe manage.py preparar_roles --administrador gestor_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Abre [http://127.0.0.1:8000/](http://127.0.0.1:8000/) e inicia sesión con `gestor_demo` y la contraseña que elegiste. El Administrador de IdentiCore **no** es superusuario de Django. Para apagar el servidor, pulsa `Ctrl+C`. `runserver` es solo para desarrollo local.

## Pantallas y permisos

Todas las rutas se abren en la misma dirección local. Los permisos se comprueban en el servidor, no solo en el menú.

| Pantalla | Ruta | Qué permite |
| --- | --- | --- |
| Entrada | `/` | Redirige al inicio de sesión o a **Mi cuenta** si ya iniciaste sesión. |
| Iniciar sesión | `/cuentas/iniciar-sesion/` | Abre **Inicio** para el administrador y **Mi cuenta** para el usuario común. |
| Inicio · Panel de control | `/panel/inicio/` | Solo el Administrador: indicadores, gráficos y actividad reciente. |
| Mi cuenta | `/panel/` | Consultar tu propio perfil. |
| Cambiar contraseña | `/cuentas/cambiar-contrasena/` | Cambiar tu contraseña confirmando la actual. |
| Usuarios | `/usuarios/` | Con permiso: buscar, crear, consultar, editar, activar y desactivar cuentas. |
| Roles y permisos | `/roles/` | Como Administrador: consultar y asignar roles. Cambiar un rol invalida las sesiones anteriores de la cuenta afectada. |
| Auditoría | `/auditoria/` | Con permiso: consultar y filtrar los eventos, sin opciones de edición. |
| Cerrar sesión | Botón del menú | Terminar la sesión y volver directamente al inicio de sesión. |

## Recorrido para revisar el sistema

1. Como **Administrador**, abre **Usuarios → Nueva cuenta** y crea una cuenta común de prueba.
2. Abre **Roles y permisos** para revisar los perfiles y **Auditoría** para localizar el alta de la cuenta.
3. Cierra sesión y entra como **Usuario común**. Comprueba que en el menú solo aparecen **Mi cuenta** y **Cerrar sesión**, y que el servidor te deniega el acceso a las vistas de administración, incluso si escribes su dirección.
4. Usa **Cerrar sesión** y vuelve a `/panel/`. Debe pedirte iniciar sesión otra vez.

La [guía de puesta en marcha y demostración](docs/architecture/phase-9.md) recoge la validación histórica desde una base nueva: **33 migraciones**, **siete pantallas** y **87 pruebas** con PostgreSQL. La [verificación posterior](docs/architecture/phase-8.md#verificación-de-esta-rama) registró **118 pruebas** sin omisiones. Es evidencia de ejecución local, no una certificación de seguridad ni una guía de producción.

## Pruebas, arquitectura y guías

### Comprobaciones rápidas

Desde la raíz del repositorio, con las dependencias instaladas:

```powershell
.\.venv\Scripts\python.exe manage.py check --settings=config.settings.testing
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
```

Las pruebas rápidas no necesitan una conexión a PostgreSQL. Las de integración se omiten por defecto; para ejecutarlas sigue la [preparación de una base de pruebas aislada](docs/architecture/phase-2.md) y la [guía de pruebas funcionales y de seguridad](docs/architecture/phase-8.md). No uses tu base de desarrollo ni una de producción para la integración. La [configuración de GitHub Actions](.github/workflows/ci.yml) incluye comprobaciones rápidas y un trabajo independiente con PostgreSQL.

### Cómo se organiza el código

[Abre el diagrama editable de arquitectura en Draw.io](docs/architecture/identicore.drawio). En Draw.io, selecciona **Archivo → Abrir desde → Dispositivo** y elige el archivo del repositorio.

Una solicitud pasa por las rutas y el middleware de Django, llega a una vista que utiliza formularios o plantillas, y aplica las reglas de negocio antes de acceder a PostgreSQL mediante el ORM. Los módulos comparten **un solo proceso web de Django**; no son microservicios.

| Carpeta | Contenido |
| --- | --- |
| [`config/`](config/) | Rutas principales y configuración de desarrollo, pruebas y producción. |
| [`apps/`](apps/) | Cuentas, usuarios, control de acceso, auditoría, panel y funciones compartidas. |
| [`templates/`](templates/) | Plantillas de la interfaz en español. |
| [`tests/`](tests/) | Pruebas rápidas y de integración. |
| [`docs/architecture/`](docs/architecture/) | Decisiones y evidencias por fase: [arquitectura](docs/architecture/phase-1.md), [roles](docs/architecture/phase-5.md), [auditoría](docs/architecture/phase-6.md), [revisión de código](docs/architecture/phase-7.md) y [demostración](docs/architecture/phase-9.md). |

`main` es la rama principal. Para proponer cambios nuevos, trabaja en una rama aparte; no necesitas crear una rama `develop` para ejecutar el proyecto.

### Si no arranca

| Síntoma | Qué revisar |
| --- | --- |
| No hay conexión con PostgreSQL | Comprueba que el servicio esté activo y que coincidan el host, el puerto y las credenciales de `.env`. |
| Falta una tabla | Verifica que Django apunta a tu base local y revisa el plan de migraciones antes de aplicarlo. |
| No aparece **Roles** | Comprueba que la cuenta tiene el rol **Administrador**. Inicia sesión de nuevo si el rol acaba de cambiar. |
| El puerto 8000 está ocupado | Cambia el comando a `runserver 127.0.0.1:8001` y abre la dirección con el puerto 8001. |
