
"""Vue des indications RFID et des commandes de simulation."""

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QLabel, QPushButton


class VueRFID(QObject):

    carte_simulee = pyqtSignal(object)

    def __init__(self, fenetre, parent=None):

        super().__init__(parent)

        self.fenetre = fenetre

        self.statut = QLabel("RFID : initialisation")

        fenetre.accueil.layout().addWidget(
            self.statut
        )

    def parcours_actif(self):

        page = self.fenetre.pile.currentWidget()

        if page is self.fenetre.pages.get("confirmation_depot"):

            return "depot"

        if page is self.fenetre.pages.get("paiement_rfid"):

            return "paiement"

        return None

    def afficher_statut(self, message):

        self.statut.setText(message)

    def afficher_simulation(self, cartes):

        self.afficher_statut(
            "SIMULATION : RFID, impression, rangement "
            "et barrière simulés.\n"
            "Comptes et transactions temporaires."
        )

        depot = self.fenetre.pages["confirmation_depot"]

        paiement = self.fenetre.pages["paiement_rfid"]

        for identifiant, texte in cartes:

            for page in (depot, paiement):

                bouton = QPushButton("SIMULER : " + texte)

                bouton.clicked.connect(
                    lambda checked=False, rfid=identifiant:
                    self.carte_simulee.emit(rfid)
                )

                if page is paiement:

                    page.layout().addRow(bouton)

                else:

                    page.layout().addWidget(bouton)
