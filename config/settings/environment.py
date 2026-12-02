"""Validate environment values without opening connections."""

from collections.abc import Mapping


def required(values: Mapping[str, str], name: str) -> str:
    value = values.get(name, "")
    if not value.strip():
        raise ValueError(f"Configura la variable {name}.")
    return value


def secret_key(values: Mapping[str, str]) -> str:
    key = required(values, "SECUREACCESS_SECRET_KEY")
    if len(key) < 50 or key.startswith("django-insecure-"):
        raise ValueError("SECUREACCESS_SECRET_KEY debe ser una clave privada de al menos 50 caracteres.")
    return key


def production_hosts(values: Mapping[str, str]) -> list[str]:
    raw = required(values, "SECUREACCESS_ALLOWED_HOSTS")
    hosts = [item.strip() for item in raw.split(",") if item.strip()]
    if not hosts or any("*" in host or host.startswith(".") for host in hosts):
        raise ValueError("SECUREACCESS_ALLOWED_HOSTS debe contener nombres concretos, sin comodines.")
    return hosts


def postgres_database(values: Mapping[str, str], *, testing: bool = False) -> dict:
    prefix = "SECUREACCESS_TEST_DB_" if testing else "SECUREACCESS_DB_"
    host = values.get(prefix + "HOST", "127.0.0.1")
    try:
        port = int(values.get(prefix + "PORT", "5432"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError as error:
        raise ValueError(f"{prefix}PORT debe ser un entero entre 1 y 65535.") from error

    defaults = {"ENGINE": "django.db.backends.postgresql", "HOST": host, "PORT": port}
    if not testing:
        return {
            **defaults,
            "NAME": required(values, prefix + "NAME"),
            "USER": required(values, prefix + "USER"),
            "PASSWORD": required(values, prefix + "PASSWORD"),
        }

    name = values.get(prefix + "NAME", "secureaccess_tests")
    run_name = values.get(prefix + "RUN_NAME", "test_secureaccess")
    if not run_name.startswith("test_") or run_name in {name, values.get("SECUREACCESS_DB_NAME")}:
        raise ValueError("SECUREACCESS_TEST_DB_RUN_NAME debe empezar con test_ y ser una base separada.")

    return {
        **defaults,
        "NAME": name,
        "USER": values.get(prefix + "USER", "secureaccess_test"),
        "PASSWORD": values.get(prefix + "PASSWORD", ""),
        "TEST": {"NAME": run_name},
    }
