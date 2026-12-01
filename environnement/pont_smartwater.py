"""Pont entre SmartWater (réservoirs + ESP32) et le module « Niveau d'eau » de Smart Environment.

Chaque mesure reçue par SmartWater (HTTP, MQTT ou simulateur) est recopiée, avec la source REAL,
sur les capteurs Smart Environment reliés au même capteur SmartWater
(``parametres = {"capteur_smartwater": <id_capteur>}``). On garde ainsi un seul flux pour l'ESP32,
et les réservoirs réels apparaissent dans le tableau de bord environnemental.
"""
import logging

from .models import CapteurEnvironnemental

log = logging.getLogger('environnement.pont')

TYPES_RELAYES = ('niveau_eau', 'distance_eau', 'volume_eau')


def capteurs_relies(capteur_smartwater):
    return (CapteurEnvironnemental.objects
            .filter(parametres__capteur_smartwater=capteur_smartwater.pk,
                    type_capteur__code__in=TYPES_RELAYES)
            .exclude(etat=CapteurEnvironnemental.PANNE)
            .select_related('type_capteur', 'station', 'module'))


def valeur_pour(code_type, mesure):
    if code_type == 'niveau_eau':
        return mesure.niveau_pct
    if code_type == 'distance_eau':
        return mesure.distance_cm
    if code_type == 'volume_eau':
        return mesure.volume_litres
    return None


def relayer_mesure(mesure):
    """Recopie une mesure SmartWater ; une erreur ici ne doit jamais bloquer la mesure d'origine."""
    from .services import enregistrer_mesure

    relayees = 0
    capteurs = sorted(capteurs_relies(mesure.capteur),
                      key=lambda c: TYPES_RELAYES.index(c.type_capteur.code))
    for capteur in capteurs:
        try:
            enregistrer_mesure(
                capteur, valeur_pour(capteur.type_capteur.code, mesure),
                source=CapteurEnvironnemental.REEL, date=mesure.date_mesure,
                meta={'transport': 'smartwater', 'id_mesure_smartwater': mesure.id_mesure},
                message_id=f'sw-{mesure.id_mesure}-{capteur.type_capteur.code}',
            )
            relayees += 1
        except ValueError as exc:  # valeur hors plage, doublon...
            log.warning('Pont SmartWater -> %s : %s', capteur.code, exc)
    return relayees


def lier_capteur_smartwater(capteur_smartwater):
    """Crée (ou met à jour) la station et les 3 capteurs REAL qui reflètent un capteur SmartWater."""
    from .models import Emplacement, ModuleEnvironnemental, StationEnvironnementale, TypeCapteur

    reservoir = capteur_smartwater.reservoir
    module = ModuleEnvironnemental.objects.get(code='eau_niveau')
    emplacement, _ = Emplacement.objects.update_or_create(
        nom=f'{reservoir.nom} – réservoir SmartWater',
        defaults=dict(description=(reservoir.emplacement or '')[:255], est_fictif=False),
    )
    station, _ = StationEnvironnementale.objects.update_or_create(
        code=f'sw-reservoir-{reservoir.pk}',
        defaults=dict(nom=(reservoir.nom if reservoir.nom.lower().startswith('réservoir')
                           else f'Réservoir {reservoir.nom}'), emplacement=emplacement,
                      description='Réservoir réel suivi par SmartWater (ESP32)'),
    )
    parametres = {'capteur_smartwater': capteur_smartwater.pk,
                  'capacite_litres': reservoir.capacite_litres,
                  'hauteur_cm': capteur_smartwater.hauteur_cm}
    capteurs = []
    for type_capteur in TypeCapteur.objects.filter(code__in=TYPES_RELAYES):
        capteur, _ = CapteurEnvironnemental.objects.update_or_create(
            code=f'sw-{capteur_smartwater.pk}-{type_capteur.code}',
            defaults=dict(nom=f'{type_capteur.nom} – {reservoir.nom}', type_capteur=type_capteur,
                          station=station, module=module, source=CapteurEnvironnemental.REEL,
                          frequence_mesure_s=capteur_smartwater.frequence_envoi_s,
                          seuil_min=type_capteur.seuil_bas_normal, seuil_max=type_capteur.seuil_haut_normal,
                          parametres=parametres),
        )
        capteurs.append(capteur)
    return station, capteurs
