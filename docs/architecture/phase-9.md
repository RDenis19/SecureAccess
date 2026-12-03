# Poner en marcha y demostrar SecureAccess

SecureAccess usa **un solo servidor Django** para todas sus pantallas y una instancia de PostgreSQL para guardar cuentas, permisos, sesiones y eventos. Esta guía es para desarrollo local en Windows; no configura un despliegue público.

## 1. Preparar Windows y la base local

Necesitas Python 3.12 y PostgreSQL nativo. Abre PowerShell en la carpeta donde está `manage.py`. Prepara una base local con una cuenta de PostgreSQL que no sea superusuario, siguiendo la [guía de PostgreSQL](phase-2.md).

```powershell
if (-not (Test-Path -LiteralPath .venv)) { py -3.12 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements/development.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Abre tu `.env` y completa `SECUREACCESS_SECRET_KEY` con la clave generada, más el nombre, usuario y contraseña de tu base local. Deja `SECUREACCESS_DB_HOST=127.0.0.1` y ajusta el puerto si tu PostgreSQL usa otro distinto a `5432`. No compartas ni subas tu `.env`. Las instrucciones anteriores no sobrescriben un archivo existente.

Comprueba la base y el usuario antes de aplicar el plan:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py shell -c "from django.db import connection; c=connection.cursor(); c.execute('SELECT current_database(), current_user'); print(*c.fetchone())"
.\.venv\Scripts\python.exe manage.py migrate --plan
```

Si los datos corresponden a tu base de desarrollo, ejecuta `.\.venv\Scripts\python.exe manage.py migrate`. Si la base ya contiene cuentas tuyas, respáldala primero. No apliques estos pasos en una base ajena, de pruebas o de producción.

## 2. Crear el primer Administrador e iniciar Django

Omite este paso si ya hay un Administrador del sistema. En una instalación nueva, ejecuta `.\.venv\Scripts\python.exe manage.py shell` y escribe las siguientes instrucciones. Usa una contraseña que no reutilices; el comando te la pide sin mostrarla en la terminal.

```python
from getpass import getpass
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

cuenta = get_user_model()(username="gestor_demo")
clave = getpass("Contraseña local del gestor: ")
validate_password(clave, cuenta)
cuenta.set_password(clave)
cuenta.save()
exit()
```

De vuelta en PowerShell, prepara el rol de esa cuenta e inicia el servidor:

```powershell
.\.venv\Scripts\python.exe manage.py preparar_roles --administrador gestor_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Abre [SecureAccess](http://127.0.0.1:8000/) y entra como `gestor_demo`. El Administrador de SecureAccess no es un superusuario de Django. Desde **Usuarios → Nueva cuenta** puedes crear otra cuenta para probar la experiencia de usuario común. Para detener el servidor, pulsa `Ctrl+C` en PowerShell.

## 3. Qué hace cada pantalla

| Pantalla | Dirección local | Acceso y uso |
|---|---|---|
| Entrada | [`/`](http://127.0.0.1:8000/) | Redirige al login o a **Mi cuenta** si la sesión ya está activa. |
| Iniciar sesión | [`/cuentas/iniciar-sesion/`](http://127.0.0.1:8000/cuentas/iniciar-sesion/) | Valida las credenciales, abre la sesión y lleva al Administrador a **Inicio**. El Usuario común llega a **Mi cuenta**. |
| Inicio | [`/panel/inicio/`](http://127.0.0.1:8000/panel/inicio/) | Tablero administrativo con indicadores y actividad según los permisos. |
| Mi cuenta | [`/panel/`](http://127.0.0.1:8000/panel/) | Cada usuario autenticado consulta su propio perfil. |
| Cambiar contraseña | [`/cuentas/cambiar-contrasena/`](http://127.0.0.1:8000/cuentas/cambiar-contrasena/) | La cuenta autenticada confirma su contraseña actual y elige una nueva. |
| Usuarios | [`/usuarios/`](http://127.0.0.1:8000/usuarios/) | Una cuenta autorizada busca, crea, consulta, edita, activa o desactiva cuentas habituales mediante las acciones de la tabla. |
| Roles y permisos | [`/roles/`](http://127.0.0.1:8000/roles/) | El Administrador consulta y asigna los roles. Un cambio de rol invalida las sesiones anteriores de esa cuenta. |
| Auditoría | [`/auditoria/`](http://127.0.0.1:8000/auditoria/) | Con permiso de lectura, consulta y filtra accesos y cambios en una bitácora sin opciones de edición. |
| Cerrar sesión | Botón del menú | Envía un formulario protegido y elimina la sesión del servidor. Luego redirige directamente al inicio de sesión. |

## 4. Recorrido breve de demostración

1. Entra como Administrador y crea `cuenta_demo` desde **Usuarios**. No muestres contraseñas ni el archivo `.env` en la demostración.
2. Consulta **Roles y permisos** para mostrar los perfiles disponibles. En **Auditoría**, verifica el evento de alta de la cuenta.
3. Cierra sesión. Entra con `cuenta_demo` y muestra que su perfil funciona pero **Usuarios**, **Roles** y **Auditoría** no están disponibles. Abrir una de esas direcciones con esa cuenta debe mostrar acceso denegado.
4. Usa **Cerrar sesión** y vuelve a abrir **Mi cuenta**. Debe pedir inicio de sesión otra vez.

Los hallazgos y las correcciones están en la [fase 7](phase-7.md). Los cinco casos académicos, las pruebas adicionales y los resultados se pueden reproducir con la [fase 8](phase-8.md).

## Validación del arranque

Se ejecutó este recorrido en Windows con una base de desarrollo nueva y ficticia en PostgreSQL 16.16. Django leyó el `.env` local, aplicó **33 migraciones** y preparó el Administrador sin concederle privilegios de superusuario. Las siete pantallas respondieron por HTTP local, incluida la consulta de Auditoría tras crear una cuenta; se comprobaron también el cierre de sesión, la denegación al usuario común y la carga de CSS e iconos locales.

Con otra base separada se ejecutaron los **7 casos de la fase 8 y las 87 pruebas de la suite completa**, sin omisiones. Se apagaron los servicios de prueba. Esta validación no equivale a un despliegue con HTTPS público.

## Si no arranca

| Síntoma | Qué revisar |
|---|---|
| No hay conexión con PostgreSQL | Que el servicio local esté activo y que el puerto, la base y el usuario de `.env` sean los correctos. |
| Django indica que falta una tabla | Confirma qué base usa el proyecto y revisa el plan antes de ejecutar las migraciones. |
| Entras pero no ves **Roles** | Comprueba que la cuenta pertenezca al grupo Administrador de SecureAccess. Vuelve a iniciar sesión si su rol acaba de cambiar. |
| El puerto 8000 está ocupado | Usa otro puerto local al llamar a `runserver` y abre esa dirección en el navegador. |

`runserver` sirve para desarrollo. Un despliegue público necesita su propia configuración de producción, HTTPS y verificación del entorno.
