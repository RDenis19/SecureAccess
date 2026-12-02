import unittest

from config.settings.environment import postgres_database, production_hosts, secret_key


class EnvironmentTest(unittest.TestCase):
    def setUp(self):
        self.dev = {
            "SECUREACCESS_DB_NAME": "secureaccess_dev",
            "SECUREACCESS_DB_USER": "secureaccess_app",
            "SECUREACCESS_DB_PASSWORD": "test-value-not-a-credential",
            "SECUREACCESS_DB_PORT": "5433",
        }

    def test_postgres_uses_only_the_configured_connection(self):
        config = postgres_database(self.dev)
        self.assertEqual(config["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(config["NAME"], "secureaccess_dev")
        self.assertEqual(config["HOST"], "127.0.0.1")
        self.assertEqual(config["PORT"], 5433)

        with self.assertRaisesRegex(ValueError, "SECUREACCESS_DB_PASSWORD"):
            postgres_database({key: value for key, value in self.dev.items() if not key.endswith("_PASSWORD")})

    def test_testing_ignores_development_credentials(self):
        config = postgres_database(self.dev, testing=True)
        self.assertNotEqual(config["USER"], self.dev["SECUREACCESS_DB_USER"])
        self.assertEqual(config["PASSWORD"], "")
        self.assertEqual(config["TEST"], {"NAME": "test_secureaccess"})

    def test_testing_rejects_run_name_without_the_test_prefix(self):
        with self.assertRaisesRegex(ValueError, "SECUREACCESS_TEST_DB_RUN_NAME"):
            postgres_database({**self.dev, "SECUREACCESS_TEST_DB_RUN_NAME": "otra_base"}, testing=True)

    def test_testing_rejects_a_run_name_shared_with_development(self):
        values = {
            **self.dev,
            "SECUREACCESS_DB_NAME": "test_secureaccess_dev",
            "SECUREACCESS_TEST_DB_RUN_NAME": "test_secureaccess_dev",
        }
        with self.assertRaisesRegex(ValueError, "SECUREACCESS_TEST_DB_RUN_NAME"):
            postgres_database(values, testing=True)

    def test_testing_rejects_a_run_name_shared_with_the_test_connection(self):
        values = {
            "SECUREACCESS_TEST_DB_NAME": "test_secureaccess_conexion",
            "SECUREACCESS_TEST_DB_RUN_NAME": "test_secureaccess_conexion",
        }
        with self.assertRaisesRegex(ValueError, "SECUREACCESS_TEST_DB_RUN_NAME"):
            postgres_database(values, testing=True)

    def test_production_requires_explicit_hosts_and_secret(self):
        with self.assertRaisesRegex(ValueError, "SECUREACCESS_SECRET_KEY"):
            secret_key({})
        with self.assertRaisesRegex(ValueError, "SECUREACCESS_ALLOWED_HOSTS"):
            production_hosts({"SECUREACCESS_ALLOWED_HOSTS": "*"})
        self.assertEqual(
            production_hosts({"SECUREACCESS_ALLOWED_HOSTS": "acceso.example.com, localhost"}),
            ["acceso.example.com", "localhost"],
        )
