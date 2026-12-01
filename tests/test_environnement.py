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
        self.assertEqual(TypeCapteur.objects.count(), 16)
        self.assertEqual(StationEnvironnementale.objects.count(), 3)
        self.assertEqual(CapteurEnvironnemental.objects.count(), 32)
        self.assertEqual(ScenarioSimulation.objects.count(), 6)
        self.assertEqual(self.nb_regles, 40)
        self.assertFalse(RegleAlerte.objects.filter(type_capteur__code='volume_eau').exists())

    def test_initialisation_idempotente(self):
        call_command('init_environnement', '--sans-historique', verbosity=0)
        self.assertEqual(CapteurEnvironnemental.objects.count(), 32)
        self.assertEqual(TypeCapteur.objects.count(), 16)
        self.assertEqual(ScenarioSimulation.objects.count(), 6)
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
        self.assertEqual(reponse.json()['global']['nb_capteurs'], 32)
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
