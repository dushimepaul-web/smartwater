from django.db import transaction
from django.utils import timezone

from .analysis import evaluer_alertes
from .models import (
    AlerteEnvironnementale,
    CapteurEnvironnemental,
    JournalSysteme,
    MesureEnvironnementale,
    ScenarioSimulation,
    SessionSimulation,
)


def journaliser(categorie, message, niveau=JournalSysteme.INFO, details=None, utilisateur=None,
                session=None, capteur=None):
    return JournalSysteme.objects.create(
        categorie=categorie, message=message[:255], niveau=niveau, details=details or {},
        utilisateur=utilisateur, session=session, capteur=capteur,
    )


@transaction.atomic
def enregistrer_mesure(capteur, valeur, source=None, session=None, date=None, meta=None, verifier_alertes=True):
    try:
        valeur = float(valeur)
    except (TypeError, ValueError):
        raise ValueError('La valeur doit être un nombre')
    type_capteur = capteur.type_capteur
    if valeur < type_capteur.min_physique or valeur > type_capteur.max_physique:
        raise ValueError(
            f'Valeur hors plage pour {type_capteur.nom} '
            f'({type_capteur.min_physique:g} à {type_capteur.max_physique:g} {type_capteur.unite})'
        )
    if not capteur.unite:
        capteur.unite = type_capteur.unite
    mesure = MesureEnvironnementale.objects.create(
        capteur=capteur, valeur=round(valeur, type_capteur.precision), unite=type_capteur.unite,
        source=source or capteur.source, session=session, date_mesure=date or timezone.now(),
        meta=meta or {},
    )
    capteur.valeur_actuelle = mesure.valeur
    capteur.derniere_transmission = timezone.now()
    capteur.save(update_fields=['valeur_actuelle', 'derniere_transmission', 'unite'])
    creees, resolues = ([], [])
    if verifier_alertes:
        creees, resolues = evaluer_alertes(capteur, mesure.valeur, session=session)
    return mesure, creees, resolues


def _restaurer_pannes(session):
    ids = (session.parametres or {}).get('pannes_ids') or []
    if ids:
        CapteurEnvironnemental.objects.filter(pk__in=ids, etat=CapteurEnvironnemental.PANNE).update(
            etat=CapteurEnvironnemental.ACTIF
        )
        parametres = dict(session.parametres or {})
        parametres.pop('pannes_ids', None)
        session.parametres = parametres
        session.save(update_fields=['parametres'])


@transaction.atomic
def demarrer_session(utilisateur, scenario, intervalle=10, parametres=None, nom=''):
    intervalle = max(2, min(3600, int(intervalle or 10)))
    for ancienne in SessionSimulation.objects.filter(
            etat__in=[SessionSimulation.EN_COURS, SessionSimulation.EN_PAUSE]):
        _restaurer_pannes(ancienne)
        ancienne.etat = SessionSimulation.ARRETEE
        ancienne.date_fin = timezone.now()
        ancienne.message = 'Remplacée par une nouvelle session'
        ancienne.save(update_fields=['etat', 'date_fin', 'message'])
    session = SessionSimulation.objects.create(
        nom=nom or f'{scenario.nom} – {timezone.localtime():%d/%m/%Y %H:%M}',
        scenario=scenario, etat=SessionSimulation.EN_COURS, intervalle_s=intervalle,
        parametres=parametres or {}, demarree_par=utilisateur, date_debut=timezone.now(),
        message=f'Scénario « {scenario.nom} » démarré',
    )
    journaliser('simulation', f'Session #{session.pk} démarrée : {scenario.nom}', niveau='info',
                utilisateur=utilisateur, session=session,
                details={'scenario': scenario.code, 'intervalle_s': intervalle})
    return session


def pause_session(session, utilisateur=None):
    if session.etat != SessionSimulation.EN_COURS:
        return session
    session.etat = SessionSimulation.EN_PAUSE
    session.message = 'Simulation en pause'
    session.save(update_fields=['etat', 'message'])
    journaliser('simulation', f'Session #{session.pk} mise en pause', utilisateur=utilisateur, session=session)
    return session


def reprendre_session(session, utilisateur=None):
    if session.etat != SessionSimulation.EN_PAUSE:
        return session
    session.etat = SessionSimulation.EN_COURS
    session.message = 'Simulation reprise'
    session.save(update_fields=['etat', 'message'])
    journaliser('simulation', f'Session #{session.pk} reprise', utilisateur=utilisateur, session=session)
    return session


def arreter_session(session, utilisateur=None, terminee=False):
    if session.etat in (SessionSimulation.ARRETEE, SessionSimulation.TERMINEE):
        return session
    _restaurer_pannes(session)
    session.etat = SessionSimulation.TERMINEE if terminee else SessionSimulation.ARRETEE
    session.date_fin = timezone.now()
    session.message = 'Simulation terminée' if terminee else 'Simulation arrêtée'
    session.save(update_fields=['etat', 'date_fin', 'message'])
    journaliser('simulation', f'Session #{session.pk} {session.message.lower()}',
                utilisateur=utilisateur, session=session)
    return session


def session_active():
    return (SessionSimulation.objects.filter(etat=SessionSimulation.EN_COURS)
            .select_related('scenario').order_by('-date_debut').first())


def session_courante():
    return (SessionSimulation.objects.filter(
        etat__in=[SessionSimulation.EN_COURS, SessionSimulation.EN_PAUSE])
        .select_related('scenario').order_by('-date_debut').first())


def marquer_alerte(alerte, statut):
    if statut not in dict(AlerteEnvironnementale.STATUTS):
        raise ValueError('Statut inconnu')
    alerte.statut = statut
    if statut == AlerteEnvironnementale.RESOLUE:
        alerte.date_resolution = timezone.now()
    alerte.save(update_fields=['statut', 'date_resolution'])
    return alerte


def lancer_scenario(utilisateur, code, intervalle=10, parametres=None):
    scenario = ScenarioSimulation.objects.filter(code=code, actif=True).first()
    if not scenario:
        raise ValueError('Scénario introuvable ou inactif')
    return demarrer_session(utilisateur, scenario, intervalle=intervalle, parametres=parametres)
