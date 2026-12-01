import math
import random
from datetime import timedelta

from django.db.models import Q
from django.utils import timezone

from .models import AlerteEnvironnementale, CapteurEnvironnemental, MesureEnvironnementale, RegleAlerte
from .scenarios import facteur, offset


def _diurne(heure, min_h=3, max_h=15):
    return 0.5 + 0.5 * math.sin(2 * math.pi * (heure - min_h - 6) / 24)


def _trafic(heure):
    matin = math.exp(-((heure - 8) / 2.2) ** 2)
    soir = math.exp(-((heure - 18) / 2.2) ** 2)
    return max(matin, soir)


def _interpolation_aqi(valeur, bornes):
    for bas, haut, i_bas, i_haut in bornes:
        if bas <= valeur <= haut:
            return i_bas + (i_haut - i_bas) * (valeur - bas) / (haut - bas)
    return 500.0


def calculer_aqi(pm25, pm10):
    bornes_pm25 = [
        (0, 12.0, 0, 50), (12.1, 35.4, 51, 100), (35.5, 55.4, 101, 150),
        (55.5, 150.4, 151, 200), (150.5, 250.4, 201, 300), (250.5, 500.4, 301, 500),
    ]
    bornes_pm10 = [
        (0, 54.9, 0, 50), (55.1, 154.9, 51, 100), (155.1, 254.9, 101, 150),
        (255.1, 354.9, 151, 200), (355.1, 424.9, 201, 300), (425.1, 604.9, 301, 500),
    ]
    a = _interpolation_aqi(float(pm25 or 0), bornes_pm25)
    b = _interpolation_aqi(float(pm10 or 0), bornes_pm10)
    return round(max(a, b), 0)


def _contexte_station(capteur, maintenant=None):
    maintenant = maintenant or timezone.now()
    si = maintenant - timedelta(minutes=15)
    if capteur.type_capteur.code == 'aqi':
        dernieres = (MesureEnvironnementale.objects
                     .filter(capteur__station=capteur.station,
                             date_mesure__gte=si,
                             capteur__type_capteur__code__in=['pm25', 'pm10'])
                     .order_by('-date_mesure')
                     .values('capteur__type_capteur__code', 'valeur'))
        valeurs = {}
        for ligne in dernieres:
            valeurs.setdefault(ligne['capteur__type_capteur__code'], ligne['valeur'])
        return valeurs
    if capteur.type_capteur.code in ('volume_eau', 'distance_eau'):
        m = (MesureEnvironnementale.objects
             .filter(capteur__station=capteur.station,
                     capteur__type_capteur__code='niveau_eau',
                     date_mesure__gte=si)
             .order_by('-date_mesure').first())
        return {'niveau_eau': m.valeur if m else None}
    return {}


def valeur_cible(capteur, effet, maintenant=None, contexte=None):
    maintenant = maintenant or timezone.now()
    heure = maintenant.hour + maintenant.minute / 60 + maintenant.second / 3600
    code = capteur.type_capteur.code
    d = _diurne(heure)
    trafic = _trafic(heure)
    contexte = _contexte_station(capteur, maintenant) if contexte is None else (contexte or {})
    if code == 'pm25':
        base = 10 + 24 * trafic
    elif code == 'pm10':
        base = 18 + 36 * trafic
    elif code == 'aqi':
        pm25 = contexte.get('pm25')
        pm10 = contexte.get('pm10')
        if pm25 is None:
            pm25 = 10 + 24 * trafic
        if pm10 is None:
            pm10 = 18 + 36 * trafic
        base = calculer_aqi(pm25, pm10)
    elif code == 'co2':
        base = 420 + 90 * trafic
    elif code == 'niveau_eau':
        base = 58 + 20 * math.sin(2 * math.pi * (heure - 6) / 24)
    elif code == 'volume_eau':
        niveau = contexte.get('niveau_eau')
        capacite = float(capteur.parametres.get('capacite_litres', 1000))
        if niveau is None:
            niveau = 58 + 20 * math.sin(2 * math.pi * (heure - 6) / 24)
        base = capacite * niveau / 100
    elif code == 'distance_eau':
        niveau = contexte.get('niveau_eau')
        hauteur = float(capteur.parametres.get('hauteur_cm', 120))
        if niveau is None:
            niveau = 58 + 20 * math.sin(2 * math.pi * (heure - 6) / 24)
        base = hauteur * (1 - niveau / 100)
    elif code == 'ph':
        base = 7.2 + 0.12 * math.sin(2 * math.pi * heure / 24)
    elif code == 'turbidite':
        base = 4.5 + 3.5 * d
    elif code == 'temperature_eau':
        base = 23 + 2.5 * d
    elif code == 'conductivite':
        base = 415 + 55 * d
    elif code == 'temperature_ext':
        base = 22 + 7 * d
    elif code == 'humidite_ext':
        base = 72 - 20 * d
    elif code == 'pression':
        base = 1013 + 4 * math.sin(2 * math.pi * (heure - 6) / 24)
    elif code == 'pluie':
        base = 0
    elif code == 'vent':
        base = 9 + 6 * d
    else:
        base = capteur.type_capteur.valeur_initiale

    base = base * facteur(effet, code) + offset(effet, code)
    if code == 'pluie':
        pluie_scenario = float(effet.get('pluie') or 0)
        if pluie_scenario > 0:
            base += pluie_scenario * (0.65 + 0.35 * math.sin(2 * math.pi * heure / 3) ** 2)
        base = max(0.0, base)
    if code == 'vent':
        base += float(effet.get('vent') or 0)
    return base


def ecart_type_bruit(type_capteur, cible, volatilite=1.0):
    etendue = max(1.0, type_capteur.max_physique - type_capteur.min_physique)
    plafond = etendue * 0.008
    relatif = abs(cible) * 0.025 + 0.05
    return max(0.01, min(plafond, relatif)) * volatilite


def generer_valeur(capteur, effet, maintenant=None):
    maintenant = maintenant or timezone.now()
    contexte = _contexte_station(capteur, maintenant)
    cible = valeur_cible(capteur, effet, maintenant, contexte)
    type_capteur = capteur.type_capteur
    volatilite = float(effet.get('volatilite') or 1.0)
    bruit = random.gauss(0, ecart_type_bruit(type_capteur, cible, volatilite))
    precedente = capteur.valeur_actuelle
    if precedente is None:
        valeur = cible + bruit
    else:
        valeur = precedente + (cible - precedente) * 0.42 + bruit
    valeur = max(type_capteur.min_physique, min(type_capteur.max_physique, valeur))
    return round(valeur, type_capteur.precision)


def regles_pour(capteur):
    return RegleAlerte.objects.filter(actif=True).filter(
        Q(capteur=capteur)
        | Q(capteur__isnull=True, type_capteur=capteur.type_capteur)
        | Q(capteur__isnull=True, type_capteur__isnull=True, module=capteur.module)
    )


STATUTS_OUVERTS = [AlerteEnvironnementale.OUVERTE, AlerteEnvironnementale.ACQUITTEE]

# Détection croisée (EF-12) : forte pluie + montée rapide du niveau d'eau = risque d'inondation.
SEUIL_PLUIE_FORTE_MM_H = 10.0
SEUIL_MONTEE_NIVEAU_PTS = 5.0
FENETRE_MONTEE_MIN = 30
SEUIL_NIVEAU_HAUT_PCT = 90.0


def alerte_ouverte(cle):
    return AlerteEnvironnementale.objects.filter(cle_dedup=cle, statut__in=STATUTS_OUVERTS).first()


def signaler(ouverte, valeur=None):
    """La situation persiste : on compte une occurrence de plus au lieu de créer une alerte."""
    ouverte.valeur = valeur if valeur is not None else ouverte.valeur
    ouverte.nb_occurrences = (ouverte.nb_occurrences or 1) + 1
    ouverte.derniere_occurrence = timezone.now()
    ouverte.save(update_fields=['valeur', 'nb_occurrences', 'derniere_occurrence'])
    return ouverte


def resoudre_automatiquement(ouverte):
    ouverte.statut = AlerteEnvironnementale.RESOLUE
    ouverte.date_resolution = timezone.now()
    ouverte.save(update_fields=['statut', 'date_resolution'])
    return ouverte


def evaluer_alertes(capteur, valeur, session=None):
    from .services import journaliser

    creees, resolues = [], []
    for regle in regles_pour(capteur):
        cle = f'regle:{regle.id_regle}:capteur:{capteur.id_capteur}'
        ouverte = alerte_ouverte(cle)
        if regle.est_depassee(valeur):
            if ouverte:
                signaler(ouverte, valeur)
                continue
            message = regle.message or (
                f'{capteur.nom} : {valeur:g} {capteur.unite} '
                f"{'dépasse' if regle.operateur in ('>', '>=') else 'est sous'} le seuil {regle.seuil:g} {capteur.unite}"
            )
            alerte = AlerteEnvironnementale.objects.create(
                regle=regle, capteur=capteur, station=capteur.station, module=capteur.module,
                niveau=regle.niveau, message=message[:255], valeur=valeur, seuil=regle.seuil, cle_dedup=cle,
            )
            creees.append(alerte)
            journaliser('alerte', message, niveau=regle.niveau, session=session, capteur=capteur,
                        details={'regle': regle.id_regle, 'valeur': valeur})
        elif ouverte:
            resolues.append(resoudre_automatiquement(ouverte))
            journaliser('alerte', f'Retour à la normale : {capteur.nom}', niveau='info', session=session,
                        capteur=capteur)
    return creees, resolues


def evaluer_capteurs_hors_ligne(session=None):
    from .services import journaliser

    for capteur in CapteurEnvironnemental.objects.filter(etat=CapteurEnvironnemental.ACTIF,
                                                         station__statut='active'):
        cle = f'hors_ligne:{capteur.id_capteur}'
        ouverte = alerte_ouverte(cle)
        if not capteur.en_ligne:
            if not ouverte:
                message = f'{capteur.nom} ne transmet plus depuis trop longtemps'
                AlerteEnvironnementale.objects.create(
                    capteur=capteur, station=capteur.station, module=capteur.module,
                    niveau=AlerteEnvironnementale.AVERTISSEMENT, message=message, cle_dedup=cle,
                )
                journaliser('capteur', message, niveau='warning', session=session, capteur=capteur)
        elif ouverte:
            resoudre_automatiquement(ouverte)
            journaliser('capteur', f'{capteur.nom} est de nouveau en ligne', session=session, capteur=capteur)


def _pluie_pour(station):
    """Pluie (mm/h) vue par la station, sinon la plus forte pluie récente des autres stations."""
    capteurs = list(CapteurEnvironnemental.objects.filter(
        type_capteur__code='pluie', valeur_actuelle__isnull=False).exclude(etat=CapteurEnvironnemental.PANNE)
        .select_related('station'))
    capteurs = [c for c in capteurs if c.en_ligne]
    locaux = [c.valeur_actuelle for c in capteurs if c.station_id == station.pk]
    if locaux:
        return max(locaux)
    return max((c.valeur_actuelle for c in capteurs), default=None)


def _montee_niveau(capteur, maintenant):
    depuis = maintenant - timedelta(minutes=FENETRE_MONTEE_MIN)
    ancienne = (MesureEnvironnementale.objects.filter(capteur=capteur, date_mesure__gte=depuis)
                .order_by('date_mesure', 'id_mesure').first())
    if not ancienne or capteur.valeur_actuelle is None:
        return 0.0
    return capteur.valeur_actuelle - ancienne.valeur


def evaluer_risque_inondation(session=None, capteur_niveau=None):
    """Crée (ou résout) une alerte critique par station quand forte pluie et montée des eaux se cumulent.

    Appelée à chaque mesure de niveau d'eau (pour ce seul capteur) : le compteur d'occurrences suit
    donc le rythme des mesures du réservoir.
    """
    from .services import journaliser

    maintenant = timezone.now()
    creees = []
    niveaux = (CapteurEnvironnemental.objects.filter(type_capteur__code='niveau_eau',
                                                     valeur_actuelle__isnull=False)
               .exclude(etat=CapteurEnvironnemental.PANNE).select_related('station', 'module'))
    if capteur_niveau is not None:
        niveaux = niveaux.filter(pk=capteur_niveau.pk)
    for capteur in niveaux:
        station = capteur.station
        cle = f'inondation:station:{station.pk}'
        ouverte = alerte_ouverte(cle)
        pluie = _pluie_pour(station)
        montee = _montee_niveau(capteur, maintenant)
        risque = (pluie is not None and pluie >= SEUIL_PLUIE_FORTE_MM_H
                  and (montee >= SEUIL_MONTEE_NIVEAU_PTS or capteur.valeur_actuelle >= SEUIL_NIVEAU_HAUT_PCT))
        if risque:
            if ouverte:
                signaler(ouverte, capteur.valeur_actuelle)
                continue
            message = (f"Risque d'inondation – {station.nom} : pluie {pluie:g} mm/h, "
                       f"niveau {capteur.valeur_actuelle:g} % (+{montee:.1f} pts en {FENETRE_MONTEE_MIN} min)")
            alerte = AlerteEnvironnementale.objects.create(
                capteur=capteur, station=station, module=capteur.module,
                niveau=AlerteEnvironnementale.CRITIQUE, message=message[:255],
                valeur=capteur.valeur_actuelle, cle_dedup=cle,
            )
            creees.append(alerte)
            journaliser('alerte', message, niveau='critical', session=session, capteur=capteur,
                        details={'pluie_mm_h': pluie, 'montee_pts': round(montee, 1), 'type': 'inondation'})
        elif ouverte:
            resoudre_automatiquement(ouverte)
            journaliser('alerte', f"Fin du risque d'inondation – {station.nom}", niveau='info',
                        session=session, capteur=capteur)
    return creees
