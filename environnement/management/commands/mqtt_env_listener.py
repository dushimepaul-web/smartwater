import json
import ssl

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

from environnement.models import CapteurEnvironnemental
from environnement.services import MesureDoublon, enregistrer_mesure, journaliser


class Command(BaseCommand):
    help = 'Écoute les mesures des capteurs environnementaux publiées en MQTT'

    def add_arguments(self, parser):
        parser.add_argument('--sans-cle', action='store_true',
                            help="Accepter les messages sans clé d'API (broker privé uniquement)")

    def handle(self, *args, sans_cle, **options):
        try:
            import paho.mqtt.client as mqtt
        except ImportError:
            raise CommandError('Installez paho-mqtt : pip install paho-mqtt')

        prefixe = getattr(settings, 'MQTT_TOPIC_PREFIXE', 'smartwater/capteurs')
        topic = f'{prefixe}/env/+/mesure'
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='smartwater-env-django')
        if settings.MQTT_USER:
            client.username_pw_set(settings.MQTT_USER, settings.MQTT_PASSWORD)
        if settings.MQTT_TLS:
            client.tls_set(cert_reqs=ssl.CERT_REQUIRED)

        def on_connect(c, userdata, flags, reason_code, properties=None):
            if reason_code == 0:
                c.subscribe(topic, qos=1)
                self.stdout.write(self.style.SUCCESS(
                    f'Connecté à {settings.MQTT_HOST}:{settings.MQTT_PORT} – écoute de {topic}'))
            else:
                self.stderr.write(f'Connexion refusée : {reason_code}')

        def on_message(c, userdata, msg):
            close_old_connections()
            try:
                identifiant = msg.topic.split('/')[-2]
                brut = msg.payload.decode().strip()
                donnees = json.loads(brut) if brut.startswith('{') else {'valeur': brut}
                if identifiant.isdigit():
                    capteur = CapteurEnvironnemental.objects.select_related('type_capteur').get(pk=int(identifiant))
                else:
                    capteur = CapteurEnvironnemental.objects.select_related('type_capteur').get(code=identifiant)
                if not sans_cle and donnees.get('cle') != capteur.cle_api:
                    self.stderr.write(f'[{msg.topic}] clé invalide – message ignoré')
                    journaliser('mqtt', f'Clé invalide pour {capteur.code}', niveau='warning', capteur=capteur)
                    return
                mesure, creees, _ = enregistrer_mesure(
                    capteur, donnees.get('valeur', donnees.get('value')), source=CapteurEnvironnemental.REEL,
                    meta={'transport': 'mqtt', 'topic': msg.topic},
                    message_id=donnees.get('message_id'),
                )
                self.stdout.write(f'[{msg.topic}] {mesure.valeur} {mesure.unite}')
                for alerte in creees:
                    journaliser('alerte', alerte.message, niveau=alerte.niveau, capteur=capteur)
            except MesureDoublon as e:
                self.stdout.write(f'[{msg.topic}] doublon ignoré : {e}')
            except CapteurEnvironnemental.DoesNotExist:
                self.stderr.write(f'[{msg.topic}] capteur inconnu')
            except (ValueError, json.JSONDecodeError) as e:
                self.stderr.write(f'[{msg.topic}] message invalide : {e}')

        client.on_connect = on_connect
        client.on_message = on_message
        try:
            client.connect(settings.MQTT_HOST, settings.MQTT_PORT, keepalive=60)
        except OSError as e:
            raise CommandError(f'Broker MQTT injoignable ({settings.MQTT_HOST}:{settings.MQTT_PORT}) : {e}')
        try:
            client.loop_forever()
        except KeyboardInterrupt:
            client.disconnect()
