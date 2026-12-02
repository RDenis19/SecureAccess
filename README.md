# SecureAccess

Sistema académico de gestión de usuarios y control de acceso por roles. La **fase 2** prepara el esquema inicial de PostgreSQL y sus comprobaciones. Todavía no incluye inicio de sesión ni gestión de cuentas.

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

Sigue la [guía de PostgreSQL y migraciones](docs/architecture/phase-2.md) para preparar una base nueva, revisar el plan y aplicar las migraciones. Después ejecuta `python manage.py runserver` y abre [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Esa misma guía explica cómo ejecutar las pruebas con PostgreSQL en una base temporal separada.

## Trabajar en equipo

- `main`: versión estable. `develop`: integración. Cada cambio entra por una rama `feature/…` y un Pull Request revisado por otro integrante.
- GitHub Actions conserva las comprobaciones rápidas y añade un trabajo independiente para migraciones y persistencia con PostgreSQL nativo; no necesita credenciales del repositorio para la base.
- Consulta [las decisiones de arquitectura de la fase 1](docs/architecture/phase-1.md).
