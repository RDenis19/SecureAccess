from django.core.exceptions import PermissionDenied
from django.core.management.base import BaseCommand, CommandError

from apps.access_control.services import provision_first_admin


class Command(BaseCommand):
    help = "Prepara los dos roles y asigna una cuenta existente como primer Administrador."

    def add_arguments(self, parser):
        parser.add_argument("--administrador", required=True, help="Nombre de una cuenta activa y no técnica.")

    def handle(self, *args, **options):
        try:
            changed = provision_first_admin(options["administrador"])
        except PermissionDenied as error:
            raise CommandError(str(error)) from error
        if changed:
            self.stdout.write(self.style.SUCCESS("Roles preparados. El Administrador debe iniciar sesión."))
        else:
            self.stdout.write("Los roles ya están preparados para esta cuenta.")
