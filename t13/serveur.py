from PyQt6.QtCore import QObject, QTimer


class ServeurMQTT(QObject):
    def __init__(self, transport, service, parent=None):
        super().__init__(parent)
        self.transport, self.service = transport, service
        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self.publier)
        transport.message.connect(self.traiter)
        transport.connexion.connect(self.connexion)

    def connexion(self, ok, texte):
        print(texte, flush=True)
        if ok:
            self.publier()

    def traiter(self, topic, payload, retained):
        retour = self.service.traiter(topic, payload, retained)
        if retour:
            self.transport.publier(*retour)
            self.publier()

    def publier(self):
        if not self.transport.client.is_connected():
            return
        try:
            for topic, message in self.service.instantanes().items():
                # Instantanés non retained + périodiques : pas de faux état ancien au démarrage.
                self.transport.publier(topic, message)
        except Exception as erreur:
            self.transport.publier('anomalies', {'version': 1, 'simulation': self.service.stationnement.simulation, 'anomalies': [{'code': 'LECTURE', 'message': str(erreur)}]})

    def demarrer(self):
        self.transport.demarrer()
        self.timer.start()

    def fermer(self):
        self.timer.stop()
        self.transport.fermer()
        self.service.journal.fermer()
