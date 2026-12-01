import logging
import time

from .analysis import evaluer_capteurs_hors_ligne, generer_valeur
from .models import CapteurEnvironnemental
from django.db.models import Q

from .scenarios import effets, types_api_simules
from .services import arreter_session, enregistrer_mesure, journaliser, session_active

log = logging.getLogger('environnement.engine')

PRIORITE_TYPES = {
    'niveau_eau': 0,
    'pm25': 1,
    'pm10': 2,
    'pluie': 0,
    'aqi': 3,
    'volume_eau': 4,
    'distance_eau': 5,
}


class MoteurCapteursVirtuels:
    def __init__(self, intervalle_defaut=10, verbeux=False):
        self.intervalle_defaut = max(2, int(intervalle_defaut))
        self.verbeux = verbeux
        self.arrete = False
        self.compteur = 0

    def boucle(self):
        journaliser('moteur', 'Moteur de capteurs virtuels démarré', niveau='info',
                    details={'intervalle_defaut': self.intervalle_defaut})
        while not self.arrete:
            try:
                resultat = self.pas()
                attente = resultat['intervalle'] if resultat else 5
            except Exception:
                log.exception('Erreur du moteur de capteurs virtuels')
                journaliser('moteur', 'Erreur pendant un cycle de simulation', niveau='error')
                attente = 5
            time.sleep(max(2, attente))
        journaliser('moteur', 'Moteur de capteurs virtuels arrêté', niveau='info')

    def pas(self):
        session = session_active()
        if not session:
            return None
        self.compteur += 1
        scenario = session.scenario
        parametres = dict(scenario.parametres or {})
        parametres.update(session.parametres or {})
        effet = effets(scenario.code, parametres)
        self._appliquer_pannes(session, effet)
        # Capteurs simulés, plus les capteurs API (Open-Meteo) que le scénario prend en charge
        # le temps de la session (pollution de l'air, fortes pluies...).
        filtre_source = Q(source=CapteurEnvironnemental.SIMULE)
        api_simules = types_api_simules(effet)
        if api_simules:
            filtre_source |= Q(source=CapteurEnvironnemental.API, type_capteur__code__in=api_simules)
        capteurs = list(
            CapteurEnvironnemental.objects.filter(
                filtre_source, etat=CapteurEnvironnemental.ACTIF, station__statut='active',
            ).select_related('type_capteur', 'module', 'station')
        )
        capteurs.sort(key=lambda c: (PRIORITE_TYPES.get(c.type_capteur.code, 10), c.id_capteur))
        mesures = 0
        for capteur in capteurs:
            try:
                mesure, creees, resolues = enregistrer_mesure(
                    capteur, generer_valeur(capteur, effet), session=session,
                    source=CapteurEnvironnemental.SIMULE,
                    meta={'scenario': scenario.code},
                )
                mesures += 1
                if self.verbeux:
                    print(f'{capteur.code}: {mesure.valeur} {mesure.unite}')
                for alerte in creees:
                    journaliser('alerte', alerte.message, niveau=alerte.niveau, session=session,
                                capteur=capteur)
            except Exception:
                log.exception('Capteur %s : échec de génération', capteur.code)
        evaluer_capteurs_hors_ligne(session)
        if scenario.duree_s and session.duree_ecoulee_s >= scenario.duree_s:
            arreter_session(session, terminee=True)
            journaliser('simulation', f'Scénario « {scenario.nom} » terminé automatiquement',
                        session=session)
        if self.compteur % 30 == 0:
            journaliser('moteur', f'{mesures} mesures générées par cycle', session=session,
                        details={'capteurs': len(capteurs), 'scenario': scenario.code})
        return {'mesures': mesures, 'intervalle': session.intervalle_s}

    def _appliquer_pannes(self, session, effet):
        parametres = dict(session.parametres or {})
        if parametres.get('pannes_ids'):
            return
        nombre = int(effet.get('pannes') or 0)
        if not nombre:
            return
        capteurs = list(CapteurEnvironnemental.objects.filter(
            etat=CapteurEnvironnemental.ACTIF,
            source=CapteurEnvironnemental.SIMULE).order_by('id_capteur')[:nombre])
        ids = [c.pk for c in capteurs]
        if not ids:
            return
        CapteurEnvironnemental.objects.filter(pk__in=ids).update(etat=CapteurEnvironnemental.PANNE)
        parametres['pannes_ids'] = ids
        session.parametres = parametres
        session.save(update_fields=['parametres'])
        journaliser('simulation', f'Panne simulée sur {len(ids)} capteur(s)', niveau='warning',
                    session=session, details={'capteurs': ids})


def demarrer_une_fois(intervalle_defaut=10):
    moteur = MoteurCapteursVirtuels(intervalle_defaut=intervalle_defaut, verbeux=True)
    return moteur.pas()
