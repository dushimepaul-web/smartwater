from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from environnement.engine import MoteurCapteursVirtuels, demarrer_une_fois


class Command(BaseCommand):
    help = 'Exécute le moteur de capteurs virtuels Smart Environment'

    def add_arguments(self, parser):
        parser.add_argument('--intervalle', type=int, default=10, help='secondes entre deux cycles')
        parser.add_argument('--une-fois', action='store_true', dest='une_fois', help='exécuter un seul cycle')
        parser.add_argument('--verbeux', action='store_true', help='afficher chaque mesure')

    def handle(self, *args, intervalle, une_fois, verbeux, **options):
        if une_fois:
            resultat = demarrer_une_fois(intervalle_defaut=intervalle)
            if resultat is None:
                self.stdout.write(self.style.WARNING(
                    'Aucune session de simulation active. Démarrez un scénario depuis le centre de contrôle.'))
            else:
                self.stdout.write(self.style.SUCCESS(f"{resultat['mesures']} mesures générées."))
            return
        verrou = self._prendre_verrou()
        if not verrou:
            raise CommandError('Une autre instance du moteur utilise déjà la base.')
        moteur = MoteurCapteursVirtuels(intervalle_defaut=intervalle, verbeux=verbeux)
        self.stdout.write(self.style.SUCCESS(
            'Moteur démarré. Démarrez un scénario dans Smart Environment. Ctrl+C pour arrêter.'))
        try:
            moteur.boucle()
        except KeyboardInterrupt:
            moteur.arrete = True
            self.stdout.write('\nMoteur arrêté.')
        finally:
            self._liberer_verrou()

    def _prendre_verrou(self):
        if connection.vendor != 'mysql':
            return True
        with connection.cursor() as curseur:
            curseur.execute("SELECT GET_LOCK('smartwater_virtual_engine', 0)")
            return curseur.fetchone()[0] == 1

    def _liberer_verrou(self):
        if connection.vendor != 'mysql':
            return
        try:
            with connection.cursor() as curseur:
                curseur.execute("SELECT RELEASE_LOCK('smartwater_virtual_engine')")
                curseur.fetchone()
        except Exception:
            pass
