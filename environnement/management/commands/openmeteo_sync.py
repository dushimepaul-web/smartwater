import json
import time
import urllib.error
import urllib.request

from django.core.management.base import BaseCommand
from django.utils import timezone

from environnement.models import CapteurEnvironnemental, StationEnvironnementale
from environnement.services import enregistrer_mesure, journaliser, types_api_simules_actifs

AIR_QUALITY_URL = 'https://air-quality-api.open-meteo.com/v1/air-quality'
FORECAST_URL = 'https://api.open-meteo.com/v1/forecast'

# Type de capteur (Smart Environment) -> champ renvoyé par Open-Meteo.
CHAMPS_AIR = {
    'pm25': 'pm2_5',
    'pm10': 'pm10',
    'aqi': 'us_aqi',
    'ozone': 'ozone',
}
# Le CO2 (modèle CAMS) est demandé à part : si Open-Meteo ne le fournit pas
# pour une position, les autres mesures de l'air restent synchronisées.
CHAMPS_CO2 = {
    'co2': 'carbon_dioxide',
}
CHAMPS_METEO = {
    'temperature_ext': 'temperature_2m',
    'humidite_ext': 'relative_humidity_2m',
    'pression': 'pressure_msl',
    'pluie': 'precipitation',
    'vent': 'wind_speed_10m',
}

CHAMPS_AIR_QUERY = ','.join(sorted(set(CHAMPS_AIR.values())))
CHAMPS_METEO_QUERY = ','.join(sorted(set(CHAMPS_METEO.values())))


class Command(BaseCommand):
    help = (
        'Récupère les mesures réelles Smart Air et Smart Weather '
        'depuis les API Open-Meteo et les enregistre (source API).'
    )

    def add_arguments(self, parser):
        parser.add_argument('--intervalle', type=int, default=900,
                            help='secondes entre deux synchronisations (minimum 300)')
        parser.add_argument('--une-fois', action='store_true', dest='une_fois',
                            help='synchroniser une seule fois puis quitter')
        parser.add_argument('--verbeux', action='store_true',
                            help='afficher chaque mesure enregistrée')

    def handle(self, *args, intervalle, une_fois, verbeux, **options):
        self.verbeux = verbeux
        if une_fois:
            total = self._cycle()
            self.stdout.write(self.style.SUCCESS(f'{total} mesures Open-Meteo enregistrées.'))
            return
        self.stdout.write(self.style.SUCCESS(
            'Synchronisation Open-Meteo démarrée. Ctrl+C pour arrêter.'))
        try:
            while True:
                self._cycle()
                time.sleep(max(300, intervalle))
        except KeyboardInterrupt:
            self.stdout.write('\nSynchronisation arrêtée.')

    def _cycle(self):
        total = 0
        types_simules = types_api_simules_actifs()
        stations = (StationEnvironnementale.objects.filter(statut=StationEnvironnementale.ACTIVE)
                    .select_related('emplacement')
                    .prefetch_related('capteurs__type_capteur'))
        for station in stations:
            emplacement = station.emplacement
            if emplacement.latitude is None or emplacement.longitude is None:
                continue
            latitude = float(emplacement.latitude)
            longitude = float(emplacement.longitude)
            valeurs = {}
            valeurs.update(self._extraire(self._air_quality(latitude, longitude), CHAMPS_AIR))
            valeurs.update(self._extraire(self._co2(latitude, longitude), CHAMPS_CO2))
            for code, valeur in self._extraire(
                    self._meteo(latitude, longitude), CHAMPS_METEO).items():
                if code == 'pluie':
                    valeur = round(valeur * 4, 2)  # mm sur 15 min -> mm/h
                valeurs[code] = valeur
            for capteur in station.capteurs.all():
                if capteur.type_capteur.code not in valeurs:
                    continue
                if capteur.type_capteur.code in types_simules:
                    continue  # un scénario simule ce type pendant la session en cours
                total += self._enregistrer(capteur, valeurs[capteur.type_capteur.code])
        if total:
            journaliser('capteur', f'{total} mesures Open-Meteo synchronisées',
                        details={'fournisseur': 'open-meteo'})
        self.stdout.write(
            f'{timezone.localtime():%Y-%m-%d %H:%M:%S} : {total} mesures Open-Meteo')
        return total

    @staticmethod
    def _extraire(donnees, correspondance):
        valeurs = {}
        for code, champ in correspondance.items():
            valeur = donnees.get(champ)
            if valeur is not None:
                valeurs[code] = float(valeur)
        return valeurs

    def _enregistrer(self, capteur, valeur):
        try:
            enregistrer_mesure(
                capteur, valeur,
                source=CapteurEnvironnemental.API,
                meta={'fournisseur': 'open-meteo'},
            )
        except (TypeError, ValueError) as exc:
            if self.verbeux:
                self.stderr.write(f'{capteur.code}: {exc}')
            return 0
        if self.verbeux:
            self.stdout.write(f'{capteur.code}: {valeur} {capteur.unite}')
        return 1

    def _air_quality(self, latitude, longitude):
        url = (f'{AIR_QUALITY_URL}?latitude={latitude}&longitude={longitude}'
               f'&current={CHAMPS_AIR_QUERY}')
        return self._get(url)

    def _co2(self, latitude, longitude):
        url = f'{AIR_QUALITY_URL}?latitude={latitude}&longitude={longitude}&current=carbon_dioxide'
        return self._get(url)

    def _meteo(self, latitude, longitude):
        url = (f'{FORECAST_URL}?latitude={latitude}&longitude={longitude}'
               f'&current={CHAMPS_METEO_QUERY}')
        return self._get(url)

    def _get(self, url):
        requete = urllib.request.Request(url, headers={'User-Agent': 'SmartWater-IoT/1.0'})
        try:
            with urllib.request.urlopen(requete, timeout=15) as reponse:
                donnees = json.loads(reponse.read().decode('utf-8'))
        except (urllib.error.URLError, ValueError, TimeoutError) as exc:
            self.stderr.write(f'Open-Meteo inaccessible : {exc}')
            return {}
        return donnees.get('current') or {}
