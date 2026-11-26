"""Transport d'essai : aucune impression physique, aucun mouvement reel."""
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from communications.billetterie_can import encoder_demande


class CANSimule(QObject):
    impression_etat_recu = pyqtSignal(int, int, int)
    simulation = True

    def __init__(self, scenario="succes", parent=None):
        super().__init__(parent)
        if scenario not in ("succes", "erreur", "silence"):
            raise ValueError("Scenario de simulation inconnu.")
        self.scenario = scenario
        self.trames = []
        self.commandes = {}
        self.traitees = set()
        self.minuteries = []

    def _plus_tard(self, delai, sequence, resultat, erreur):
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(lambda: self.impression_etat_recu.emit(sequence, resultat, erreur))
        self.minuteries.append(timer)
        timer.start(delai)

    def envoyer(self, identifiant, donnees):
        self.trames.append((identifiant, bytes(donnees)))
        print(f"CAN SIMULE {identifiant:#05x} : {donnees.hex(' ')}", flush=True)
        if identifiant == 0x360 and len(donnees) == 8:
            self.commandes[donnees[0]] = donnees
        elif identifiant == 0x361 and len(donnees) == 7:
            sequence = donnees[0]
            if sequence not in self.commandes or sequence in self.traitees:
                return
            self.traitees.add(sequence)
            if self.scenario == "silence":
                return
            self._plus_tard(150, sequence, 1, 0)
            self._plus_tard(400, sequence, 3 if self.scenario == "erreur" else 2,
                            1 if self.scenario == "erreur" else 0)

    def fermer(self):
        for timer in self.minuteries:
            timer.stop()
