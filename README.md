# SecureAccess

Sistema académico de gestión de usuarios y control de acceso por roles. En la **fase 1** se prepara la base de Django; todavía no se pueden iniciar sesiones ni gestionar cuentas. Las migraciones se ejecutarán en la fase 2, tras comprobar la configuración de PostgreSQL.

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

## Comprobar la fase 1

```bash
python -m unittest discover -s tests -p test_environment.py -v
python manage.py check --settings=config.settings.testing
python -m pytest -q
python -m ruff check .
```

La primera comprobación solo usa la biblioteca estándar. Las demás requieren las dependencias indicadas. Las pruebas iniciales no usan una base de datos ni ejecutan migraciones. Después de preparar la conexión local, `python manage.py runserver` muestra la portada de comprobación en [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Django puede avisar que faltan migraciones; no las apliques hasta la revisión de la fase 2.

## Trabajar en equipo

- `main`: versión estable. `develop`: integración. Cada cambio entra por una rama `feature/…` y un Pull Request revisado por otro integrante.
- La configuración de GitHub Actions comprueba sintaxis y comportamiento base sin Docker, sin secretos y sin migraciones. El registro de usuarios, el acceso por rol y las pruebas con PostgreSQL se añaden por fase.
- Consulta [la arquitectura y los límites de la fase](docs/architecture/phase-1.md).
