import math
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from environnement.analysis import ecart_type_bruit, evaluer_alertes, valeur_cible
from environnement.models import (
    AlerteEnvironnementale,
    CapteurEnvironnemental,
    Emplacement,
    JournalSysteme,
    MesureEnvironnementale,
    ModuleEnvironnemental,
    RegleAlerte,
    ScenarioSimulation,
    StationEnvironnementale,
    TypeCapteur,
)
from environnement.scenarios import EFFETS_SYSTEME, effets
from environnement.services import demarrer_session, journaliser

MODULES = [
    ('air', "Qualité de l'air", 'Particules fines, CO₂, ozone et indice de qualité de l\'air', 'bi-wind', '#0d6efd', 1),
    ('eau_niveau', "Niveau d'eau", 'Réservoirs, remplissage, vidange et débordement', 'bi-droplet', '#0dcaf0', 2),
    ('eau_qualite', "Qualité de l'eau", 'pH, turbidité, température et conductivité', 'bi-droplet-half', '#20c997', 3),
    ('meteo', 'Météorologie', 'Pression, pluie, vent et conditions extérieures', 'bi-cloud-sun', '#6f42c1', 4),
]

TYPES = {
    'air': [
        dict(code='pm25', nom='Particules PM2.5', unite='µg/m³', icone='bi-layers',
             min_physique=0, max_physique=500, valeur_initiale=15, seuil_haut_normal=35,
             seuil_critique_haut=75, precision=1),
        dict(code='pm10', nom='Particules PM10', unite='µg/m³', icone='bi-layers-half',
             min_physique=0, max_physique=600, valeur_initiale=30, seuil_haut_normal=80,
             seuil_critique_haut=150, precision=1),
        dict(code='aqi', nom='Indice de qualité de l\'air (AQI)', unite='indice', icone='bi-speedometer2',
             min_physique=0, max_physique=500, valeur_initiale=40, seuil_haut_normal=100,
             seuil_critique_haut=200, precision=0),
        dict(code='co2', nom='Dioxyde de carbone (CO₂)', unite='ppm', icone='bi-cloud-fog2',
             min_physique=300, max_physique=5000, valeur_initiale=420, seuil_haut_normal=1000,
             seuil_critique_haut=2000, precision=0),
        dict(code='ozone', nom='Ozone (O₃)', unite='µg/m³', icone='bi-cloud-haze',
             min_physique=0, max_physique=500, valeur_initiale=30, seuil_haut_normal=100,
             seuil_critique_haut=180, precision=0),
    ],
    'eau_niveau': [
        dict(code='niveau_eau', nom='Niveau d\'eau', unite='%', icone='bi-droplet',
             min_physique=0, max_physique=100, valeur_initiale=60, seuil_bas_normal=25, seuil_haut_normal=90,
             seuil_critique_bas=10, seuil_critique_haut=97, precision=1),
        dict(code='volume_eau', nom='Volume d\'eau', unite='L', icone='bi-cup-straw',
             min_physique=0, max_physique=100000, valeur_initiale=600, precision=0),
        dict(code='distance_eau', nom='Distance capteur-surface', unite='cm', icone='bi-arrows-vertical',
             min_physique=0, max_physique=500, valeur_initiale=48, precision=1),
    ],
    'eau_qualite': [
        dict(code='ph', nom='pH de l\'eau', unite='pH', icone='bi-droplet-half',
             min_physique=0, max_physique=14, valeur_initiale=7.2, seuil_bas_normal=6.5, seuil_haut_normal=8.5,
             seuil_critique_bas=5.5, seuil_critique_haut=9.5, precision=2),
        dict(code='turbidite', nom='Turbidité', unite='NTU', icone='bi-water',
             min_physique=0, max_physique=1000, valeur_initiale=5, seuil_haut_normal=10,
             seuil_critique_haut=30, precision=1),
        dict(code='temperature_eau', nom='Température de l\'eau', unite='°C', icone='bi-thermometer-water',
             min_physique=-5, max_physique=50, valeur_initiale=23, seuil_bas_normal=12, seuil_haut_normal=32,
             seuil_critique_bas=5, seuil_critique_haut=40, precision=1),
        dict(code='conductivite', nom='Conductivité électrique', unite='µS/cm', icone='bi-lightning-charge',
             min_physique=0, max_physique=5000, valeur_initiale=450, seuil_haut_normal=1000,
             seuil_critique_haut=2000, precision=0),
    ],
    'meteo': [
        dict(code='temperature_ext', nom='Température extérieure', unite='°C', icone='bi-thermometer-sun',
             min_physique=-10, max_physique=55, valeur_initiale=24, seuil_bas_normal=15, seuil_haut_normal=32,
             seuil_critique_bas=8, seuil_critique_haut=40, precision=1),
        dict(code='humidite_ext', nom='Humidité extérieure', unite='%', icone='bi-cloud-drizzle',
             min_physique=0, max_physique=100, valeur_initiale=70, seuil_bas_normal=25, seuil_haut_normal=90,
             seuil_critique_bas=10, seuil_critique_haut=98, precision=1),
        dict(code='pression', nom='Pression atmosphérique', unite='hPa', icone='bi-speedometer',
             min_physique=850, max_physique=1100, valeur_initiale=1013, seuil_bas_normal=980,
             seuil_haut_normal=1045, seuil_critique_bas=950, seuil_critique_haut=1070, precision=1),
        dict(code='pluie', nom='Intensité des précipitations', unite='mm/h', icone='bi-cloud-rain-heavy',
             min_physique=0, max_physique=200, valeur_initiale=0, seuil_haut_normal=10,
             seuil_critique_haut=50, precision=1),
        dict(code='vent', nom='Vitesse du vent', unite='km/h', icone='bi-wind',
             min_physique=0, max_physique=200, valeur_initiale=10, seuil_haut_normal=40,
             seuil_critique_haut=80, precision=1),
    ],
}

# Modules alimentés par les API Open-Meteo (données réelles) au lieu du moteur virtuel.
MODULES_OPENMETEO = {'air', 'meteo'}

STATIONS = [
    dict(code='buj-centre', nom='Station Centre-ville', ville='Bujumbura', latitude='-3.382000',
         longitude='29.361000', description='Station fictive du centre administratif',
         modules=['air', 'meteo']),
    dict(code='buj-rohero', nom='Station Rohero', ville='Bujumbura', latitude='-3.375000',
         longitude='29.365000', description='Station fictive résidentielle de Rohero',
         modules=['eau_niveau', 'eau_qualite']),
    dict(code='buj-kinindo', nom='Station Kinindo', ville='Bujumbura', latitude='-3.410000',
         longitude='29.355000', description='Station fictive de démonstration à Kinindo',
         modules=['air', 'eau_niveau', 'eau_qualite', 'meteo']),
]

SCENARIOS = {
    'normal': dict(module=None, description="Conditions environnementales stables et réalistes."),
    'pollution_air': dict(module='air', description="Pic de pollution : PM2.5, PM10, CO₂ et ozone en hausse."),
    'fortes_pluies': dict(module='meteo', description="Fortes précipitations, baisse de pression et montée du niveau d'eau."),
    'risque_inondation': dict(module='eau_niveau', description="Pluie forte et montée rapide du niveau des eaux."),
    'penurie_eau': dict(module='eau_niveau', description="Baisse progressive du niveau des réservoirs."),
    'contamination_eau': dict(module='eau_qualite', description="pH, turbidité et conductivité anormaux."),
    'panne_capteur': dict(module=None, description="Trois capteurs cessent de transmettre."),
    'personnalise': dict(module=None, description="Scénario défini manuellement par l'administrateur."),
}


class Command(BaseCommand):
    help = 'Initialise Smart Environment : modules, stations, capteurs, scénarios et règles'

    def add_arguments(self, parser):
        parser.add_argument('--heures', type=int, default=24, help='heures d\'historique à générer')
        parser.add_argument('--sans-historique', action='store_true')
        parser.add_argument('--demarrer', action='store_true', help='démarrer une session normale')

    @transaction.atomic
    def handle(self, *args, heures, sans_historique, demarrer, **options):
        modules = {}
        for code, nom, description, icone, couleur, ordre in MODULES:
            module, _ = ModuleEnvironnemental.objects.update_or_create(
                code=code, defaults=dict(nom=nom, description=description, icone=icone,
                                         couleur=couleur, ordre=ordre))
            modules[code] = module
        self.stdout.write(f'{len(modules)} modules prêts.')

        types = {}
        for code_module, definitions in TYPES.items():
            for definition in definitions:
                type_capteur, _ = TypeCapteur.objects.update_or_create(
                    code=definition['code'],
                    defaults=dict(module=modules[code_module], **{k: v for k, v in definition.items()
                                                                  if k != 'code'}),
                )
                types[definition['code']] = type_capteur
        self.stdout.write(f'{len(types)} types de capteurs prêts.')

        codes_types = {definition['code'] for definitions in TYPES.values()
                       for definition in definitions}
        types_obsoletes = TypeCapteur.objects.exclude(code__in=codes_types)
        CapteurEnvironnemental.objects.filter(type_capteur__in=types_obsoletes).delete()
        types_obsoletes.delete()

        modules_obsoletes = ModuleEnvironnemental.objects.exclude(code__in=set(modules))
        CapteurEnvironnemental.objects.filter(module__in=modules_obsoletes).delete()
        TypeCapteur.objects.filter(module__in=modules_obsoletes).delete()
        ScenarioSimulation.objects.filter(module__in=modules_obsoletes).update(module=None, actif=False)
        modules_obsoletes.delete()

        stations = []
        for definition in STATIONS:
            emplacement, _ = Emplacement.objects.update_or_create(
                nom=f"{definition['nom']} – emplacement",
                defaults=dict(ville=definition['ville'], pays='Burundi',
                              latitude=definition['latitude'], longitude=definition['longitude'],
                              description=definition['description'], est_fictif=True),
            )
            station, _ = StationEnvironnementale.objects.update_or_create(
                code=definition['code'],
                defaults=dict(nom=definition['nom'], emplacement=emplacement, statut='active',
                              description=definition['description']),
            )
            stations.append((station, definition['modules']))
        self.stdout.write(f'{len(stations)} stations prêtes.')

        capteurs = []
        for station, codes_modules in stations:
            for code_module in codes_modules:
                for definition in TYPES[code_module]:
                    type_capteur = types[definition['code']]
                    parametres = {}
                    if code_module == 'eau_niveau':
                        parametres = {'capacite_litres': 1500 if 'kinindo' in station.code else 1000,
                                      'hauteur_cm': 120}
                    capteur, _ = CapteurEnvironnemental.objects.update_or_create(
                        code=f'{station.code}-{type_capteur.code}',
                        defaults=dict(nom=f'{type_capteur.nom} – {station.nom}', type_capteur=type_capteur,
                                      station=station, module=modules[code_module],
                                      source=(CapteurEnvironnemental.API
                                              if code_module in MODULES_OPENMETEO
                                              else CapteurEnvironnemental.SIMULE),
                                      etat=CapteurEnvironnemental.ACTIF,
                                      frequence_mesure_s=(900 if code_module in MODULES_OPENMETEO else 10),
                                      seuil_min=type_capteur.seuil_bas_normal,
                                      seuil_max=type_capteur.seuil_haut_normal,
                                      parametres=parametres),
                    )
                    capteurs.append(capteur)
        self.stdout.write(f'{len(capteurs)} capteurs prêts.')

        for code, infos in SCENARIOS.items():
            ScenarioSimulation.objects.update_or_create(
                code=code,
                defaults=dict(nom=dict(ScenarioSimulation.CODES)[code],
                              description=infos['description'],
                              module=modules[infos['module']] if infos['module'] else None,
                              parametres=EFFETS_SYSTEME.get(code, {}),
                              duree_s=0, est_systeme=True, actif=True),
            )
        self.stdout.write(f'{len(SCENARIOS)} scénarios prêts.')
        ScenarioSimulation.objects.exclude(code__in=list(SCENARIOS)).update(actif=False)

        for type_capteur in types.values():
            if type_capteur.code == 'volume_eau':
                obsoletes = RegleAlerte.objects.filter(type_capteur=type_capteur)
                AlerteEnvironnementale.objects.filter(regle__in=obsoletes).delete()
                obsoletes.delete()
                continue
            definitions = []
            if type_capteur.seuil_haut_normal is not None:
                definitions.append((
                    f'{type_capteur.nom} élevé', RegleAlerte.SUP_EGAL, type_capteur.seuil_haut_normal,
                    AlerteEnvironnementale.AVERTISSEMENT, 'au-dessus du seuil normal'))
            if type_capteur.seuil_critique_haut is not None:
                definitions.append((
                    f'{type_capteur.nom} critique haut', RegleAlerte.SUP_EGAL,
                    type_capteur.seuil_critique_haut, AlerteEnvironnementale.CRITIQUE, 'à un niveau critique'))
            if type_capteur.seuil_bas_normal is not None:
                definitions.append((
                    f'{type_capteur.nom} bas', RegleAlerte.INF_EGAL, type_capteur.seuil_bas_normal,
                    AlerteEnvironnementale.AVERTISSEMENT, 'sous le seuil normal'))
            if type_capteur.seuil_critique_bas is not None:
                definitions.append((
                    f'{type_capteur.nom} critique bas', RegleAlerte.INF_EGAL,
                    type_capteur.seuil_critique_bas, AlerteEnvironnementale.CRITIQUE,
                    'à un niveau critique bas'))
            for nom, operateur, seuil, niveau, suffixe in definitions:
                RegleAlerte.objects.update_or_create(
                    nom=nom, type_capteur=type_capteur,
                    defaults=dict(operateur=operateur, seuil=seuil, niveau=niveau,
                                  module=type_capteur.module,
                                  message=f'{type_capteur.nom} {suffixe}'),
                )
        self.stdout.write(f'{RegleAlerte.objects.count()} règles d\'alerte prêtes.')

        if not sans_historique:
            total = self._historique(capteurs, heures)
            self.stdout.write(f'{total} mesures d\'historique simulées.')

        for capteur in capteurs:
            if capteur.valeur_actuelle is not None:
                evaluer_alertes(capteur, capteur.valeur_actuelle)

        from environnement.pont_smartwater import lier_capteur_smartwater
        from reservoirs.models import Capteur as CapteurSmartWater
        lies = 0
        for capteur_sw in CapteurSmartWater.objects.select_related('reservoir'):
            lier_capteur_smartwater(capteur_sw)
            lies += 1
        if lies:
            self.stdout.write(f'{lies} réservoir(s) SmartWater relié(s) au module Niveau d\'eau (source REAL).')

        journaliser('systeme', 'Initialisation Smart Environment terminée', niveau='info',
                    details={'modules': len(modules), 'capteurs': len(capteurs),
                             'regles': RegleAlerte.objects.count()})

        if demarrer and not ScenarioSimulation.objects.filter(
                sessions__etat='en_cours').exists():
            session = demarrer_session(None, ScenarioSimulation.objects.get(code='normal'), intervalle=10)
            self.stdout.write(f'Session #{session.pk} démarrée.')

        self.stdout.write(self.style.SUCCESS(
            'Smart Environment prêt. Lancez : python manage.py moteur_virtuel'))

    def _historique(self, capteurs, heures):
        maintenant = timezone.now()
        debut = maintenant - timedelta(hours=max(1, heures))
        pas = timedelta(minutes=15)
        total = 0
        for capteur in capteurs:
            if capteur.source != CapteurEnvironnemental.SIMULE:
                continue
            if capteur.mesures.exists():
                continue
            type_capteur = capteur.type_capteur
            valeur = type_capteur.valeur_initiale
            points = []
            instant = debut
            i = 0
            while instant <= maintenant:
                cible = valeur_cible(capteur, effets('normal'), instant)
                bruit = random.gauss(0, ecart_type_bruit(type_capteur, cible, 0.5))
                valeur = valeur + (cible - valeur) * 0.45 + bruit
                valeur = max(type_capteur.min_physique, min(type_capteur.max_physique, valeur))
                points.append(MesureEnvironnementale(
                    capteur=capteur, valeur=round(valeur, type_capteur.precision), unite=type_capteur.unite,
                    source=CapteurEnvironnemental.SIMULE, date_mesure=instant,
                    meta={'historique': True, 'scenario': 'normal'},
                ))
                i += 1
                instant = debut + pas * i
            if points:
                MesureEnvironnementale.objects.bulk_create(points, batch_size=500)
                total += len(points)
                capteur.valeur_actuelle = points[-1].valeur
                capteur.derniere_transmission = maintenant
                capteur.save(update_fields=['valeur_actuelle', 'derniere_transmission'])
        return total
