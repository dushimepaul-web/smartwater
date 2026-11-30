from datetime import timedelta

from django.db.models import Q
from django.utils import timezone

from .models import (
    AlerteEnvironnementale,
    CapteurEnvironnemental,
    MesureEnvironnementale,
    ModuleEnvironnemental,
    ScenarioSimulation,
    StationEnvironnementale,
)
from .services import session_courante

PERIODES = {
    '1h': ('Dernière heure', timedelta(hours=1), 60),
    '24h': ('24 heures', timedelta(hours=24), 96),
    '7j': ('7 derniers jours', timedelta(days=7), 84),
    '30j': ('30 jours', timedelta(days=30), 90),
}
PERIODE_DEFAUT = '24h'


def periode_valide(code, defaut=PERIODE_DEFAUT):
    return code if code in PERIODES else defaut


def serie_capteur(capteur, periode=PERIODE_DEFAUT, maintenant=None):
    _, duree, nb = PERIODES[periode_valide(periode)]
    fin = maintenant or timezone.now()
    debut = fin - duree
    pas = duree / nb
    sommes, comptes = [0.0] * nb, [0] * nb
    lignes = (MesureEnvironnementale.objects
              .filter(capteur=capteur, date_mesure__gte=debut, date_mesure__lte=fin)
              .values_list('date_mesure', 'valeur').order_by().iterator(chunk_size=4000))
    for date, valeur in lignes:
        i = min(nb - 1, int((date - debut) / pas))
        sommes[i] += valeur
        comptes[i] += 1
    return {
        'capteur': capteur.pk,
        'nom': capteur.nom,
        'unite': capteur.unite,
        'periode': periode_valide(periode),
        'debut': debut.isoformat(),
        'fin': fin.isoformat(),
        'points': [
            {'t': (debut + pas * (i + 0.5)).isoformat(), 'valeur': round(sommes[i] / comptes[i], 2)}
            for i in range(nb) if comptes[i]
        ],
    }


def _etat_module(module):
    capteurs = list(CapteurEnvironnemental.objects.filter(module=module).select_related('type_capteur'))
    if not capteurs:
        return 'inconnu'
    niveaux = [c.niveau_valeur() for c in capteurs if c.valeur_actuelle is not None]
    if 'critique' in niveaux:
        return 'critique'
    if 'avertissement' in niveaux:
        return 'avertissement'
    return 'normal' if niveaux else 'inconnu'


def valeurs_par_type(module, capteurs=None):
    capteurs = capteurs if capteurs is not None else list(
        CapteurEnvironnemental.objects.filter(module=module)
        .select_related('type_capteur', 'station').order_by('type_capteur__id_type', 'id_capteur')
    )
    resultat = {}
    for capteur in capteurs:
        code = capteur.type_capteur.code
        entree = resultat.setdefault(code, {
            'code': code,
            'nom': capteur.type_capteur.nom,
            'unite': capteur.type_capteur.unite,
            'icone': capteur.type_capteur.icone,
            'valeurs': [],
            'capteur': capteur,
        })
        if capteur.valeur_actuelle is not None:
            entree['valeurs'].append(capteur.valeur_actuelle)
        if entree['capteur'].valeur_actuelle is None and capteur.valeur_actuelle is not None:
            entree['capteur'] = capteur
    for entree in resultat.values():
        valeurs = entree.pop('valeurs')
        entree['valeur'] = round(sum(valeurs) / len(valeurs), 1) if valeurs else None
        entree['etat'] = entree['capteur'].niveau_valeur()
    return list(resultat.values())


def resume_global():
    stations = StationEnvironnementale.objects.all()
    capteurs = list(CapteurEnvironnemental.objects.select_related('type_capteur', 'module', 'station'))
    alertes = AlerteEnvironnementale.objects.filter(
        statut__in=[AlerteEnvironnementale.NOUVELLE, AlerteEnvironnementale.LUE])
    modules = []
    for module in ModuleEnvironnemental.objects.all():
        capteurs_module = [c for c in capteurs if c.module_id == module.pk]
        modules.append({
            'module': module,
            'nb_capteurs': len(capteurs_module),
            'nb_actifs': sum(1 for c in capteurs_module if c.statut_reel == 'actif'),
            'nb_pannes': sum(1 for c in capteurs_module if c.etat == CapteurEnvironnemental.PANNE),
            'etat': _etat_module(module),
            'valeurs': valeurs_par_type(module, capteurs_module),
            'alertes': alertes.filter(module=module).count(),
        })
    critiques = alertes.filter(niveau=AlerteEnvironnementale.CRITIQUE).count()
    avertissements = alertes.filter(niveau=AlerteEnvironnementale.AVERTISSEMENT).count()
    etat_global = 'critique' if critiques else ('avertissement' if avertissements else 'normal')
    return {
        'nb_stations': stations.count(),
        'nb_stations_actives': stations.filter(statut='active').count(),
        'nb_capteurs': len(capteurs),
        'nb_capteurs_actifs': sum(1 for c in capteurs if c.statut_reel == 'actif'),
        'nb_capteurs_panne': sum(1 for c in capteurs if c.etat == CapteurEnvironnemental.PANNE),
        'nb_capteurs_hors_ligne': sum(1 for c in capteurs if c.statut_reel == 'inactif'),
        'nb_alertes_critiques': critiques,
        'nb_alertes_avertissement': avertissements,
        'nb_alertes_nouvelles': alertes.filter(statut=AlerteEnvironnementale.NOUVELLE).count(),
        'etat_global': etat_global,
        'modules': modules,
        'session': session_courante(),
        'dernieres_alertes': list(alertes.select_related('module', 'station', 'capteur')[:8]),
    }


def contexte_module(code, periode=PERIODE_DEFAUT):
    module = ModuleEnvironnemental.objects.filter(code=code).first()
    if not module:
        return None
    capteurs = list(CapteurEnvironnemental.objects.filter(module=module)
                    .select_related('type_capteur', 'station', 'station__emplacement').order_by('id_capteur'))
    valeurs = valeurs_par_type(module, capteurs)
    series = []
    vus = set()
    for capteur in capteurs:
        code_type = capteur.type_capteur.code
        if code_type in vus:
            continue
        vus.add(code_type)
        series.append({
            'type': code_type,
            'nom': capteur.type_capteur.nom,
            'unite': capteur.type_capteur.unite,
            'capteur': capteur,
            'serie': serie_capteur(capteur, periode),
        })
    alertes = AlerteEnvironnementale.objects.filter(module=module).select_related('capteur', 'station')[:12]
    scenarios = ScenarioSimulation.objects.filter(actif=True).filter(
        Q(module=module) | Q(module__isnull=True))
    return {
        'module': module,
        'capteurs': capteurs,
        'valeurs': valeurs,
        'series': series,
        'alertes': alertes,
        'scenarios': scenarios,
        'periode': periode_valide(periode),
        'session': session_courante(),
    }


def donnees_carte():
    stations = (StationEnvironnementale.objects.select_related('emplacement')
                .prefetch_related('capteurs__type_capteur', 'alertes'))
    resultat = []
    for station in stations:
        capteurs = list(station.capteurs.all())
        alertes = [a for a in station.alertes.all()
                   if a.statut in (AlerteEnvironnementale.NOUVELLE, AlerteEnvironnementale.LUE)]
        resultat.append({
            'code': station.code,
            'nom': station.nom,
            'statut': station.statut,
            'emplacement': station.emplacement.nom,
            'ville': station.emplacement.ville,
            'latitude': float(station.emplacement.latitude) if station.emplacement.latitude is not None else None,
            'longitude': float(station.emplacement.longitude) if station.emplacement.longitude is not None else None,
            'est_fictif': station.emplacement.est_fictif,
            'nb_capteurs': len(capteurs),
            'nb_actifs': sum(1 for c in capteurs if c.statut_reel == 'actif'),
            'nb_alertes': len(alertes),
            'alerte_critique': any(a.niveau == AlerteEnvironnementale.CRITIQUE for a in alertes),
            'dernieres': [
                {'nom': c.nom, 'valeur': c.valeur_actuelle, 'unite': c.unite, 'etat': c.niveau_valeur()}
                for c in sorted(capteurs, key=lambda x: x.id_capteur)[:4]
            ],
        })
    return resultat
