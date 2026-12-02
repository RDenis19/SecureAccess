# Acceso y sesiones en SecureAccess

En esta fase puedes iniciar sesión, consultar **Mi cuenta**, cambiar tu contraseña y cerrar sesión. No hay registro público, administración de usuarios ni asignación de roles todavía.

## Antes de levantar el sistema

1. Prepara el entorno virtual e instala las dependencias indicadas en el [README](../../README.md). La fase añade Argon2 y Django Axes.
2. Crea una base local nueva con una cuenta PostgreSQL sin privilegios de superusuario, tal como indica la [guía de PostgreSQL](phase-2.md). Completa el archivo `.env`.
3. Comprueba que Django usa tu base local nueva antes de aplicar migraciones. Con el Python del entorno virtual:

```bash
python manage.py shell -c "from django.db import connection; c = connection.cursor(); c.execute('SELECT current_database(), current_user'); print(*c.fetchone())"
python manage.py migrate --plan
```

Si el nombre, el usuario y el plan son los esperados, ejecuta `python manage.py migrate`. Axes crea sus tablas de control de intentos. No uses estos pasos sobre bases de Umbral o producción.

### Crear una cuenta local de prueba

No hay usuarios ni contraseñas predeterminados. Para probar una cuenta **sin permisos de administración**, inicia `python manage.py shell` y ejecuta una vez:

```python
from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password


def create_demo_account():
    account = get_user_model()(username="cuenta_demo")
    password = getpass("Contraseña local de prueba: ")
    validate_password(password, account)
    account.set_password(password)
    account.save()


create_demo_account()
```

Sal de la consola y ejecuta `python manage.py runserver`. Abre [127.0.0.1:8000](http://127.0.0.1:8000/) e inicia sesión con esa cuenta. En Windows, sustituye `python` por `.\.venv\Scripts\python.exe` si no activaste el entorno.

## Qué hace cada vista

| Vista | Qué puedes hacer |
| --- | --- |
| `/` | Abrir la portada y entrar con tu cuenta. |
| `/cuentas/iniciar-sesion/` | Ingresar usuario y contraseña. El mensaje de error no revela qué dato falló. |
| `/panel/` | Consultar tus propios datos. Si no hay sesión, te lleva al ingreso. |
| `/cuentas/cambiar-contrasena/` | Confirmar la contraseña actual y elegir una nueva. La sesión actual se mantiene; las otras dejan de dar acceso. |
| Botón **Cerrar sesión** | Terminar la sesión en el servidor. La dirección de salida no cierra sesiones al abrirla como un enlace. |

## Controles y pruebas

- Las sesiones se guardan en PostgreSQL; caducan 30 minutos después de su última escritura. La cookie se configura como cookie de sesión del navegador, con `HttpOnly` y `SameSite=Lax`. En producción, las cookies de sesión y CSRF usan `Secure` y se exige HTTPS.
- Argon2 es el primer algoritmo para contraseñas nuevas. Axes limita temporalmente el acceso tras cinco fallos para el mismo usuario y dirección IP. El periodo es de 15 minutos. Se toma la IP que entrega el servidor, no cabeceras reenviadas por el cliente; configurar un proxy de confianza es un trabajo de despliegue.
- Los formularios usan protección CSRF; los errores y páginas privadas no se guardan en caché. Axes oculta los valores sensibles de los formularios y no registra los inicios del usuario con su identificador de sesión.
- `python -m pytest -q` comprueba las rutas y formularios sin servidor de base de datos. Para probar autenticación, caducidad, cambio de contraseña y Axes con PostgreSQL, sigue el procedimiento de base desechable de la [fase 2](phase-2.md).

Referencias: [autenticación de Django 5.2](https://docs.djangoproject.com/en/5.2/topics/auth/default/) y [configuración de Django Axes](https://django-axes.readthedocs.io/en/stable/4_configuration.html).
