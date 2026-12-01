from django.core.management.base import BaseCommand, CommandError

from environnement.pont_smartwater import lier_capteur_smartwater
from reservoirs.models import Capteur


class Command(BaseCommand):
    help = ("Relie les capteurs SmartWater (ESP32) au module « Niveau d'eau » de Smart Environment : "
            "chaque mesure reçue y est recopiée avec la source REAL.")

    def add_arguments(self, parser):
        parser.add_argument('capteurs', nargs='*', type=int,
                            help='identifiants des capteurs SmartWater (tous si vide)')

    def handle(self, *args, capteurs, **options):
        qs = Capteur.objects.select_related('reservoir')
        if capteurs:
            qs = qs.filter(pk__in=capteurs)
        if not qs.exists():
            raise CommandError('Aucun capteur SmartWater trouvé.')
        for capteur in qs:
            station, liste = lier_capteur_smartwater(capteur)
            self.stdout.write(f'Capteur SmartWater #{capteur.pk} -> {station.nom} ({len(liste)} capteurs REAL)')
        self.stdout.write(self.style.SUCCESS('Réservoirs reliés à Smart Environment.'))
