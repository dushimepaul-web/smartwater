from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import Utilisateur
from environnement.analysis import calculer_aqi, evaluer_alertes
from environnement.engine import MoteurCapteursVirtuels
from environnement.models import (
    AlerteEnvironnementale,
    CapteurEnvironnemental,
    MesureEnvironnementale,
    ModuleEnvironnemental,
    RegleAlerte,
    ScenarioSimulation,
    SessionSimulation,
    StationEnvironnementale,
    TypeCapteur,
)
from environnement.scenarios import effets
from environnement.services import lancer_scenario, session_courante

MDP = 'UnMotDePasse!2026'


class BaseEnv(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('init_environnement', '--sans-historique', verbosity=0)
        cls.nb_regles = RegleAlerte.objects.count()
        cls.admin = Utilisateur.objects.create_superuser('env-admin@test.bi', 'Admin Env', MDP)
        cls.user = Utilisateur.objects.create_user('env-user@test.bi', 'Utilisateur', MDP)

    def setUp(self):
        self.api = APIClient()
        self.moteur = MoteurCapteursVirtuels(verbeux=False)


class DonneesInitialesTests(BaseEnv):
    def test_modules_types_stations_et_capteurs(self):
        self.assertEqual(ModuleEnvironnemental.objects.count(), 4)
        self.assertEqual(TypeCapteur.objects.count(), 17)
        self.assertEqual(StationEnvironnementale.objects.count(), 3)
        self.assertEqual(CapteurEnvironnemental.objects.count(), 34)
        self.assertEqual(ScenarioSimulation.objects.count(), 8)
        self.assertEqual(self.nb_regles, 42)
        self.assertFalse(RegleAlerte.objects.filter(type_capteur__code='volume_eau').exists())

    def test_initialisation_idempotente(self):
        call_command('init_environnement', '--sans-historique', verbosity=0)
        self.assertEqual(CapteurEnvironnemental.objects.count(), 34)
        self.assertEqual(TypeCapteur.objects.count(), 17)
        self.assertEqual(ScenarioSimulation.objects.count(), 8)
        self.assertEqual(RegleAlerte.objects.count(), self.nb_regles)

    def test_supprime_modules_obsoletes(self):
        ModuleEnvironnemental.objects.create(code='securite', nom='Sécurité')
        call_command('init_environnement', '--sans-historique', verbosity=0)
        self.assertFalse(ModuleEnvironnemental.objects.filter(code='securite').exists())

    def test_aqi(self):
        self.assertEqual(calculer_aqi(5, 20), 21.0)
        self.assertGreater(calculer_aqi(80, 200), 150)
        self.assertEqual(calculer_aqi(0, 0), 0.0)


class MoteurTests(BaseEnv):
    def test_un_cycle_genere_des_mesures(self):
        session = lancer_scenario(self.admin, 'contamination_eau', intervalle=5)
        resultat = self.moteur.pas()
        self.assertEqual(resultat['mesures'], 14)
        self.assertEqual(MesureEnvironnementale.objects.filter(session=session).count(), 14)
        self.assertTrue(AlerteEnvironnementale.objects.filter(
            niveau=AlerteEnvironnementale.CRITIQUE).exists())
        self.assertEqual(session_courante().etat, SessionSimulation.EN_COURS)

    def test_arret_et_reprise(self):
        session = lancer_scenario(self.admin, 'normal', intervalle=5)
        from environnement.services import arreter_session, pause_session, reprendre_session
        pause_session(session, self.admin)
        self.assertEqual(SessionSimulation.objects.get(pk=session.pk).etat, SessionSimulation.EN_PAUSE)
        self.assertIsNone(self.moteur.pas())
        reprendre_session(session, self.admin)
        self.assertEqual(SessionSimulation.objects.get(pk=session.pk).etat, SessionSimulation.EN_COURS)
        arreter_session(session, self.admin)
        self.assertEqual(SessionSimulation.objects.get(pk=session.pk).etat, SessionSimulation.ARRETEE)

    def test_panne_scenario_met_des_capteurs_en_panne(self):
        session = lancer_scenario(self.admin, 'panne_capteur', intervalle=5)
        self.moteur.pas()
        session.refresh_from_db()
        ids = session.parametres.get('pannes_ids') or []
        self.assertEqual(len(ids), 3)
        self.assertEqual(CapteurEnvironnemental.objects.filter(pk__in=ids, etat='panne').count(), 3)

    def test_seuil_alerte_deduplication_et_resolution(self):
        capteur = CapteurEnvironnemental.objects.filter(type_capteur__code='turbidite').first()
        creees, _ = evaluer_alertes(capteur, 300)
        self.assertTrue(creees)
        total = AlerteEnvironnementale.objects.filter(capteur=capteur).count()
        creees2, _ = evaluer_alertes(capteur, 310)
        self.assertEqual(creees2, [])
        self.assertEqual(AlerteEnvironnementale.objects.filter(capteur=capteur).count(), total)
        evaluer_alertes(capteur, 1)
        self.assertFalse(AlerteEnvironnementale.objects.filter(
            capteur=capteur,
            statut__in=[AlerteEnvironnementale.NOUVELLE, AlerteEnvironnementale.LUE]).exists())

    def test_scenario_personnalise_modifie_la_cible(self):
        capteur = CapteurEnvironnemental.objects.filter(type_capteur__code='pm25').first()
        from environnement.analysis import valeur_cible
        normal = valeur_cible(capteur, effets('normal'))
        custom = valeur_cible(capteur, effets('personnalise', {'offsets': {'pm25': 600}}))
        self.assertAlmostEqual(custom - normal, 600, delta=1)

    def test_valeurs_dans_les_plages(self):
        lancer_scenario(self.admin, 'contamination_eau', intervalle=5)
        self.moteur.pas()
        for capteur in CapteurEnvironnemental.objects.filter(
                source=CapteurEnvironnemental.SIMULE).select_related('type_capteur'):
            self.assertGreaterEqual(capteur.valeur_actuelle, capteur.type_capteur.min_physique)
            self.assertLessEqual(capteur.valeur_actuelle, capteur.type_capteur.max_physique)


class ApiEnvironnementTests(BaseEnv):
    def test_dashboard_protege(self):
        self.assertIn(self.api.get(reverse('env-api-dashboard')).status_code, (401, 403))
        self.api.force_authenticate(self.user)
        reponse = self.api.get(reverse('env-api-dashboard'))
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.json()['global']['nb_capteurs'], 34)
        self.assertEqual(len(reponse.json()['modules']), 4)

    def test_module_et_series(self):
        self.api.force_authenticate(self.user)
        reponse = self.api.get(reverse('env-api-module', args=['air']))
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.json()['module']['code'], 'air')
        self.assertTrue(reponse.json()['capteurs'])
        self.assertEqual(self.api.get(reverse('env-api-module', args=['inconnu'])).status_code, 404)
        capteur = CapteurEnvironnemental.objects.first()
        serie = self.api.get(reverse('env-api-serie'), {'capteur': capteur.pk, 'periode': '1h'})
        self.assertEqual(serie.status_code, 200)

    def test_controle_reserve_admin(self):
        self.api.force_authenticate(self.user)
        self.assertEqual(self.api.post(reverse('env-api-control'), {'action': 'start', 'scenario': 'normal'},
                                       format='json').status_code, 403)
        self.api.force_authenticate(self.admin)
        reponse = self.api.post(reverse('env-api-control'),
                                {'action': 'start', 'scenario': 'contamination_eau', 'intervalle': 5},
                                format='json')
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(reponse.json()['session']['etat'], 'en_cours')
        pause = self.api.post(reverse('env-api-control'), {'action': 'pause'}, format='json')
        self.assertEqual(pause.json()['session']['etat'], 'en_pause')
        reprise = self.api.post(reverse('env-api-control'), {'action': 'resume'}, format='json')
        self.assertEqual(reprise.json()['session']['etat'], 'en_cours')
        arret = self.api.post(reverse('env-api-control'), {'action': 'stop'}, format='json')
        self.assertEqual(arret.json()['session']['etat'], 'arretee')
        self.assertEqual(self.api.post(reverse('env-api-control'), {'action': 'stop'}, format='json').status_code, 400)

    def test_ingestion_par_cle_api(self):
        capteur = CapteurEnvironnemental.objects.filter(type_capteur__code='turbidite').first()
        url = reverse('env-api-ingestion')
        self.assertEqual(self.api.post(url, {'valeur': 25}, format='json').status_code, 401)
        reponse = self.api.post(url, {'valeur': 25.5}, format='json', HTTP_X_API_KEY=capteur.cle_api)
        self.assertEqual(reponse.status_code, 201, reponse.content)
        self.assertEqual(reponse.json()['valeur'], 25.5)
        self.assertEqual(MesureEnvironnementale.objects.filter(capteur=capteur).count(), 1)
        self.assertEqual(self.api.post(url, {'valeur': 9999}, format='json',
                                       HTTP_X_API_KEY=capteur.cle_api).status_code, 400)
        self.assertEqual(self.api.post(url, {'valeur': 'abc'}, format='json',
                                       HTTP_X_API_KEY=capteur.cle_api).status_code, 400)

    def test_basculer_et_mesurer_capteur(self):
        capteur = CapteurEnvironnemental.objects.first()
        url = reverse('env-api-capteur-basculer', args=[capteur.pk])
        self.api.force_authenticate(self.user)
        self.assertEqual(self.api.post(url).status_code, 403)
        self.api.force_authenticate(self.admin)
        self.assertEqual(self.api.post(url).status_code, 200)
        capteur.refresh_from_db()
        self.assertEqual(capteur.etat, CapteurEnvironnemental.INACTIF)
        self.assertEqual(self.api.post(reverse('env-api-capteur-basculer', args=[capteur.pk])).status_code, 200)
        reponse = self.api.post(reverse('env-api-capteur-mesurer', args=[capteur.pk]))
        self.assertEqual(reponse.status_code, 200)
        self.assertIn('mesure', reponse.json())

    def test_alertes_api(self):
        self.api.force_authenticate(self.user)
        capteur = CapteurEnvironnemental.objects.first()
        alerte = AlerteEnvironnementale.objects.create(
            capteur=capteur, station=capteur.station, module=capteur.module,
            niveau=AlerteEnvironnementale.AVERTISSEMENT, message='Test', cle_dedup='test-1')
        reponse = self.api.get(reverse('env-api-alerte-list'), {'non_lues': 1})
        self.assertEqual(reponse.status_code, 200)
        self.assertGreaterEqual(len(reponse.json()), 1)
        self.api.post(reverse('env-api-alerte-lue', args=[alerte.pk]))
        alerte.refresh_from_db()
        self.assertEqual(alerte.statut, AlerteEnvironnementale.LUE)
        self.api.post(reverse('env-api-alerte-resoudre', args=[alerte.pk]))
        alerte.refresh_from_db()
        self.assertEqual(alerte.statut, AlerteEnvironnementale.RESOLUE)

    def test_carte_et_journaux(self):
        self.api.force_authenticate(self.user)
        carte = self.api.get(reverse('env-api-carte'))
        self.assertEqual(carte.status_code, 200)
        self.assertEqual(len(carte.json()), 3)
        self.assertIn('latitude', carte.json()[0])
        self.assertEqual(self.api.get(reverse('env-api-journaux')).status_code, 200)


class PagesEnvironnementTests(BaseEnv):
    def test_pages_protegees(self):
        for nom in ['env_dashboard', 'env_scenarios', 'env_capteurs', 'env_alertes', 'env_carte']:
            reponse = self.client.get(reverse(nom))
            self.assertEqual(reponse.status_code, 302, nom)
            self.assertIn(reverse('login'), reponse['Location'])

    def test_pages_admin_et_utilisateur(self):
        self.client.force_login(self.user)
        for nom in ['env_dashboard', 'env_scenarios', 'env_capteurs', 'env_alertes', 'env_carte']:
            self.assertEqual(self.client.get(reverse(nom)).status_code, 200, nom)
        self.assertEqual(self.client.get(reverse('env_controle')).status_code, 302)
        self.assertEqual(self.client.get(reverse('env_journaux')).status_code, 302)
        self.client.force_login(self.admin)
        for nom in ['env_dashboard', 'env_controle', 'env_scenarios', 'env_capteurs',
                    'env_alertes', 'env_carte', 'env_journaux']:
            self.assertEqual(self.client.get(reverse(nom)).status_code, 200, nom)
        for code in ['air', 'eau_niveau', 'eau_qualite', 'meteo']:
            self.assertEqual(self.client.get(reverse('env_module', args=[code])).status_code, 200, code)
        self.assertEqual(self.client.get(reverse('env_module', args=['inconnu'])).status_code, 302)

    def test_page_publique_sans_auth(self):
        reponse = self.client.get(reverse('env_public'))
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Open-Meteo')
        self.assertEqual(self.api.get(reverse('env-api-public')).status_code, 200)

    def test_controle_depuis_page(self):
        self.client.force_login(self.admin)
        reponse = self.client.post(reverse('env_controle'),
                                   {'action': 'start', 'scenario': 'normal', 'intervalle': 5})
        self.assertRedirects(reponse, reverse('env_controle'))
        self.assertIsNotNone(session_courante())
        self.client.post(reverse('env_controle'), {'action': 'stop'})
        self.assertIsNone(session_courante())

    def test_marquer_alerte_depuis_page(self):
        self.client.force_login(self.user)
        capteur = CapteurEnvironnemental.objects.first()
        alerte = AlerteEnvironnementale.objects.create(
            capteur=capteur, station=capteur.station, module=capteur.module,
            niveau=AlerteEnvironnementale.INFO, message='Info', cle_dedup='page-1')
        self.client.post(reverse('env_alertes'), {'alerte': alerte.pk, 'statut': 'resolue'})
        alerte.refresh_from_db()
        self.assertEqual(alerte.statut, AlerteEnvironnementale.RESOLUE)


class EvolutionsDossierTests(BaseEnv):
    """CO2, nouveaux scénarios, détection d'inondation, cycle des alertes, message_id, pont SmartWater."""

    def test_co2_dans_smart_air(self):
        co2 = TypeCapteur.objects.get(code='co2')
        self.assertEqual(co2.module.code, 'air')
        self.assertEqual(co2.unite, 'ppm')
        self.assertEqual(CapteurEnvironnemental.objects.filter(type_capteur=co2,
                                                               source=CapteurEnvironnemental.API).count(), 2)

    def test_scenario_pollution_simule_les_capteurs_air(self):
        lancer_scenario(self.admin, 'pollution_air', intervalle=5)
        for _ in range(4):
            self.moteur.pas()
        pm25 = CapteurEnvironnemental.objects.filter(type_capteur__code='pm25').first()
        self.assertGreater(pm25.valeur_actuelle, 35)
        derniere = pm25.derniere_mesure()
        self.assertEqual(derniere.source, CapteurEnvironnemental.SIMULE)
        self.assertEqual(derniere.meta.get('scenario'), 'pollution_air')
        self.assertTrue(AlerteEnvironnementale.objects.filter(capteur=pm25).exists())
        # Hors scénario, les capteurs API ne sont pas touchés par le moteur.
        from environnement.services import types_api_simules_actifs
        self.assertIn('co2', types_api_simules_actifs())

    def test_fortes_pluies_et_risque_inondation(self):
        from environnement.services import enregistrer_mesure
        station = StationEnvironnementale.objects.get(code='buj-kinindo')
        niveau = CapteurEnvironnemental.objects.get(station=station, type_capteur__code='niveau_eau')
        pluie = CapteurEnvironnemental.objects.get(station=station, type_capteur__code='pluie')
        enregistrer_mesure(pluie, 25)
        enregistrer_mesure(niveau, 60)
        self.assertFalse(AlerteEnvironnementale.objects.filter(cle_dedup__startswith='inondation').exists())
        enregistrer_mesure(niveau, 72)  # +12 points en quelques secondes avec 25 mm/h de pluie
        alerte = AlerteEnvironnementale.objects.get(cle_dedup=f'inondation:station:{station.pk}')
        self.assertEqual(alerte.niveau, AlerteEnvironnementale.CRITIQUE)
        enregistrer_mesure(niveau, 75)
        alerte.refresh_from_db()
        self.assertEqual(alerte.nb_occurrences, 2)
        enregistrer_mesure(pluie, 0)
        enregistrer_mesure(niveau, 74)  # l'évaluation se fait à la mesure de niveau suivante
        alerte.refresh_from_db()
        self.assertEqual(alerte.statut, AlerteEnvironnementale.RESOLUE)

    def test_scenario_fortes_pluies_moteur(self):
        lancer_scenario(self.admin, 'fortes_pluies', intervalle=5)
        for _ in range(3):
            self.moteur.pas()
        pluie = CapteurEnvironnemental.objects.filter(type_capteur__code='pluie').first()
        self.assertGreaterEqual(pluie.valeur_actuelle, 10)
        self.assertEqual(pluie.derniere_mesure().source, CapteurEnvironnemental.SIMULE)

    def test_occurrences_et_acquittement(self):
        capteur = CapteurEnvironnemental.objects.filter(type_capteur__code='turbidite').first()
        evaluer_alertes(capteur, 80)
        evaluer_alertes(capteur, 85)
        alerte = AlerteEnvironnementale.objects.filter(capteur=capteur).order_by('-id_alerte').first()
        self.assertGreaterEqual(alerte.nb_occurrences, 2)
        self.assertIsNotNone(alerte.derniere_occurrence)
        self.api.force_authenticate(self.user)
        self.api.post(reverse('env-api-alerte-acquitter', args=[alerte.pk]))
        alerte.refresh_from_db()
        self.assertEqual(alerte.statut, AlerteEnvironnementale.ACQUITTEE)
        self.assertEqual(alerte.acquittee_par, self.user)
        self.assertIsNotNone(alerte.date_acquittement)
        self.api.post(reverse('env-api-alerte-resoudre', args=[alerte.pk]))
        alerte.refresh_from_db()
        self.assertEqual(alerte.resolue_par, self.user)

    def test_message_id_sans_doublon(self):
        capteur = CapteurEnvironnemental.objects.filter(type_capteur__code='ph').first()
        url = reverse('env-api-ingestion')
        corps = {'value': 7.1, 'message_id': 'abc-123'}
        premiere = self.api.post(url, corps, format='json', HTTP_X_API_KEY=capteur.cle_api)
        self.assertEqual(premiere.status_code, 201)
        seconde = self.api.post(url, corps, format='json', HTTP_X_API_KEY=capteur.cle_api)
        self.assertEqual(seconde.status_code, 200)
        self.assertTrue(seconde.json()['doublon'])
        self.assertEqual(MesureEnvironnementale.objects.filter(message_id='abc-123').count(), 1)
        # Sans message_id fourni, chaque mesure reçoit un identifiant unique.
        autre = self.api.post(url, {'value': 7.0}, format='json', HTTP_X_API_KEY=capteur.cle_api)
        self.assertTrue(autre.json()['message_id'])

    def test_pont_smartwater_vers_niveau_eau(self):
        from reservoirs.models import Capteur, Reservoir
        from reservoirs.services import enregistrer_mesure as enregistrer_mesure_sw
        reservoir = Reservoir.objects.create(utilisateur=self.admin, nom='Cuve test', capacite_litres=2000,
                                             seuil_bas=20, seuil_haut=90)
        capteur_sw = Capteur.objects.create(reservoir=reservoir, hauteur_cm=200)
        call_command('lier_reservoirs', str(capteur_sw.pk), verbosity=0)
        enregistrer_mesure_sw(capteur_sw, 50)  # 75 %
        niveau = CapteurEnvironnemental.objects.get(code=f'sw-{capteur_sw.pk}-niveau_eau')
        volume = CapteurEnvironnemental.objects.get(code=f'sw-{capteur_sw.pk}-volume_eau')
        self.assertEqual(niveau.source, CapteurEnvironnemental.REEL)
        self.assertEqual(niveau.valeur_actuelle, 75.0)
        self.assertEqual(volume.valeur_actuelle, 1500)
        self.assertEqual(niveau.derniere_mesure().source, CapteurEnvironnemental.REEL)


class OpenMeteoTests(BaseEnv):
    def _faux_get(self, url):
        if 'carbon_dioxide' in url and 'pm2_5' not in url:
            return {'carbon_dioxide': 431.0}
        if 'air-quality' in url:
            return {'pm2_5': 12.0, 'pm10': 20.0, 'us_aqi': 45, 'ozone': 60.0}
        return {'temperature_2m': 24.0, 'relative_humidity_2m': 70, 'pressure_msl': 1012.0,
                'precipitation': 0.5, 'wind_speed_10m': 8.0}

    def test_synchronisation_avec_co2(self):
        from unittest import mock
        from environnement.management.commands.openmeteo_sync import Command
        with mock.patch.object(Command, '_get', side_effect=lambda url: self._faux_get(url)):
            call_command('openmeteo_sync', '--une-fois', verbosity=0)
        co2 = CapteurEnvironnemental.objects.filter(type_capteur__code='co2').first()
        self.assertEqual(co2.valeur_actuelle, 431.0)
        self.assertEqual(co2.derniere_mesure().source, CapteurEnvironnemental.API)
        pluie = CapteurEnvironnemental.objects.filter(type_capteur__code='pluie').first()
        self.assertEqual(pluie.valeur_actuelle, 2.0)  # 0,5 mm / 15 min -> 2 mm/h

    def test_scenario_en_cours_garde_la_main(self):
        from unittest import mock
        from environnement.management.commands.openmeteo_sync import Command
        lancer_scenario(self.admin, 'pollution_air', intervalle=5)
        with mock.patch.object(Command, '_get', side_effect=lambda url: self._faux_get(url)):
            call_command('openmeteo_sync', '--une-fois', verbosity=0)
        pm25 = CapteurEnvironnemental.objects.filter(type_capteur__code='pm25').first()
        self.assertIsNone(pm25.valeur_actuelle)  # Open-Meteo n'écrase pas la simulation en cours
        temperature = CapteurEnvironnemental.objects.filter(type_capteur__code='temperature_ext').first()
        self.assertEqual(temperature.valeur_actuelle, 24.0)
