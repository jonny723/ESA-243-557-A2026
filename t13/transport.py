"""Transport MQTT non bloquant; callbacks livrés au thread Qt par signaux."""
import json
import uuid
from PyQt6.QtCore import QObject, pyqtSignal
import paho.mqtt.client as mqtt


class TransportMQTT(QObject):
    connexion = pyqtSignal(bool, str)
    message = pyqtSignal(str, bytes, bool)

    def __init__(self, role, broker='10.50.86.13', port=1883, equipe=3, parent=None):
        super().__init__(parent)
        if equipe not in range(1, 6):
            raise ValueError('Équipe attendue : 1 à 5')
        self.prefixe = f'esa/Equipe_{equipe}/'
        self.broker, self.port, self.role = broker, port, role
        options = {'client_id': f'esa{equipe}-{role}-{uuid.uuid4().hex[:8]}', 'clean_session': True}
        if hasattr(mqtt, 'CallbackAPIVersion'):
            options['callback_api_version'] = mqtt.CallbackAPIVersion.VERSION2
        self.client = mqtt.Client(**options)
        self.client.max_queued_messages_set(50)
        self.client.reconnect_delay_set(1, 15)
        self.client.on_connect = self._connecte
        self.client.on_disconnect = lambda *args: self.connexion.emit(False, 'MQTT déconnecté — reconnexion automatique')
        self.client.on_connect_fail = lambda *args: self.connexion.emit(False, 'Broker inaccessible — nouvelle tentative')
        self.client.on_message = self._recu
        self.actif = False

    def _connecte(self, client, userdata, flags, code, properties=None):
        ok = code == 0
        if ok:
            suffixes = ('commande', 'comptes/commande') if self.role == 'rpi' else (
                'etat', 'places', 'transactions', 'anomalies', 'commande/reponse', 'comptes/reponse')
            for suffixe in suffixes:
                client.subscribe(self.prefixe + suffixe, qos=1)
        self.connexion.emit(ok, 'MQTT connecté' if ok else f'MQTT refusé : {code}')

    def _recu(self, client, userdata, message):
        if message.topic.startswith(self.prefixe) and len(message.payload) <= 262144:
            self.message.emit(message.topic[len(self.prefixe):], bytes(message.payload), bool(message.retain))

    def demarrer(self):
        self.client.connect_async(self.broker, self.port, keepalive=20)
        self.client.loop_start()
        self.actif = True

    def publier(self, suffixe, message, retain=False):
        if not self.client.is_connected():
            return False
        resultat = self.client.publish(self.prefixe + suffixe, json.dumps(message, ensure_ascii=False), qos=1, retain=retain)
        return resultat.rc == mqtt.MQTT_ERR_SUCCESS

    def fermer(self):
        if self.actif:
            self.client.disconnect()
            self.client.loop_stop()
            self.actif = False
