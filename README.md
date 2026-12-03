# SecureAccess

Sistema académico en español para gestionar cuentas, roles y permisos. Incluye autenticación, gestión de sesiones y una bitácora de accesos y acciones administrativas.

Para instalarlo, levantar todas las pantallas y preparar la demostración, empieza por la [guía final de SecureAccess](docs/architecture/phase-9.md).

## Preparar el entorno

Necesitas Python 3.12, Git y PostgreSQL instalado de forma nativa. Usa un entorno virtual por proyecto. No se requiere Docker.

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements/development.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
```

### Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements/development.txt
[ -f .env ] || cp .env.example .env
```

Completa `SECUREACCESS_SECRET_KEY` y los datos de la base de desarrollo **solo** en tu `.env` (ignorado por Git). Genera una clave en tu máquina con el Python del entorno virtual:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Usa una cuenta dedicada de PostgreSQL, sin privilegios de superusuario. No pongas la clave ni la contraseña de la base en GitHub. Ejecuta los siguientes comandos con el Python del entorno virtual; en Windows puedes usar `.\.venv\Scripts\python.exe` en lugar de activar la terminal.

## Comprobar el proyecto sin PostgreSQL

```bash
python -m unittest discover -s tests -p test_environment.py -v
python manage.py check --settings=config.settings.testing
python -m pytest -q
python -m ruff check .
```

La primera comprobación solo usa la biblioteca estándar. Las pruebas rápidas no abren conexiones ni ejecutan migraciones; las de integración se omiten si no se activan.

## Preparar la base y levantar la portada

Prepara tu base con la [guía de PostgreSQL](docs/architecture/phase-2.md). Después sigue la [guía de acceso](docs/architecture/phase-3.md) para revisar y aplicar las migraciones, crear una cuenta local y levantar el sistema.

## Gestionar cuentas

Sigue la [guía de gestión de usuarios](docs/architecture/phase-4.md) para aplicar la migración, habilitar el gestor local y usar las nuevas pantallas.

Para habilitar el primer **Administrador** y asignar roles desde el sistema, sigue la [guía de roles y permisos](docs/architecture/phase-5.md).

Para activar y consultar el registro, sigue la [guía de auditoría](docs/architecture/phase-6.md).

Consulta los [hallazgos y correcciones de la fase 7](docs/architecture/phase-7.md) para conocer los cambios en la revisión de permisos.

La [guía de pruebas de la fase 8](docs/architecture/phase-8.md) explica cómo repetir los cinco casos académicos y los recorridos funcionales de SecureAccess.

## Trabajar en equipo

- `main` es la rama principal. Para cambios nuevos, usa una rama de trabajo y acuerda la revisión antes de integrar. No necesitas crear una rama `develop` para ejecutar el proyecto.
- GitHub Actions conserva las comprobaciones rápidas y añade un trabajo independiente para migraciones y persistencia con PostgreSQL nativo; no necesita credenciales del repositorio para la base.
- Consulta [las decisiones de arquitectura de la fase 1](docs/architecture/phase-1.md).
