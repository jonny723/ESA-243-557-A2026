"""Page T04 à inscrire dans l'interface de la borne."""
import time

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QFormLayout, QLabel, QWidget


class PageTarification(QWidget):
    def __init__(self, gestion, parent=None):
        super().__init__(parent)
        self.gestion = gestion
        self.numero = None
        self.setWindowTitle("Tarification")
        formulaire = QFormLayout(self)
        self.transaction = QLabel()
        self.tarif = QLabel()
        self.duree = QLabel()
        self.montant = QLabel()
        formulaire.addRow("Transaction", self.transaction)
        formulaire.addRow("Tarif par minute commencée", self.tarif)
        formulaire.addRow("Durée facturable écoulée", self.duree)
        formulaire.addRow("Montant", self.montant)

        self.minuterie = QTimer(self)
        self.minuterie.setInterval(1000)
        self.minuterie.timeout.connect(self.actualiser)
        self.actualiser()

    def afficher_transaction(self, numero):
        self.numero = numero
        self.actualiser()

    def actualiser(self):
        maintenant = time.time()
        try:
            ligne = (self.gestion.obtenir_transaction(self.numero, maintenant)
                     if self.numero is not None else None)
            if ligne is not None:
                montant = self.gestion.calculer_montant(self.numero, maintenant)
        except (OSError, ValueError, KeyError):
            ligne = None
            statut = "Données de transaction indisponibles"
        else:
            statut = "Aucune transaction" if self.numero is None else "Transaction inconnue"

        if ligne is None:
            self.transaction.setText(statut)
            for champ in (self.tarif, self.duree, self.montant):
                champ.setText("—")
            return

        self.transaction.setText(f"{self.numero:06d} · Place {ligne['place']}")
        self.tarif.setText(f"{ligne['tarif_centimes_minute']} ¢/min")
        debut = ligne["rangement"]
        fin = ligne["demande_retrait"]
        secondes = int((maintenant if fin is None else fin) - debut) if debut is not None else 0
        minutes, reste = divmod(max(0, secondes), 60)
        self.duree.setText(f"{minutes} min {reste:02d} s")
        self.montant.setText(f"{montant} ¢")

    def showEvent(self, evenement):
        super().showEvent(evenement)
        self.actualiser()
        self.minuterie.start()

    def hideEvent(self, evenement):
        self.minuterie.stop()
        super().hideEvent(evenement)
