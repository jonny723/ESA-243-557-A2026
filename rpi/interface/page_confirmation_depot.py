
from PyQt6.QtCore import pyqtSignal

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QCheckBox
)


class PageConfirmationDepot(QWidget):

    confirmation_demandee = pyqtSignal()
    annulation_demandee = pyqtSignal()
    billet_confirme = pyqtSignal()

    def __init__(self, parent=None):

        super().__init__(parent)

        disposition = QVBoxLayout(self)

        self.texte_place = QLabel()
        disposition.addWidget(self.texte_place)

        self.message = QLabel(
            "Vérifie la place choisie avant de confirmer."
        )

        self.message.setWordWrap(True)
        disposition.addWidget(self.message)

        self.etat_impression = QLabel("")
        self.etat_impression.setWordWrap(True)
        disposition.addWidget(self.etat_impression)

        self.bouton_confirmer = QPushButton(
            "Confirmer le dépôt"
        )

        self.bouton_confirmer.clicked.connect(
            lambda checked=False:
            self.confirmation_demandee.emit()
        )

        disposition.addWidget(self.bouton_confirmer)

        self.bouton_annuler = QPushButton(
            "Annuler la réservation"
        )

        self.bouton_annuler.clicked.connect(
            lambda checked=False:
            self.annulation_demandee.emit()
        )

        disposition.addWidget(self.bouton_annuler)

        self.bouton_billet = QPushButton(
            "J’ai reçu mon billet ou noté mon numéro"
        )

        self.bouton_billet.setEnabled(False)

        self.bouton_billet.clicked.connect(
            lambda checked=False:
            self.billet_confirme.emit()
        )

        disposition.addWidget(self.bouton_billet)

        self.securite = QCheckBox(
            "Zone libre (simulation)"
        )

        disposition.addWidget(self.securite)

    def afficher_place(self, place):

        self.etat_impression.clear()

        self.texte_place.setText(
            f"Place choisie : {place}"
        )

        self.message.setText(
            "Vérifie la place choisie avant de confirmer."
        )

    def afficher_message(self, texte):

        self.message.setText(texte)

    def afficher_impression(self, texte):

        self.etat_impression.setText(texte)

    def autoriser_actions(self, autorisees):

        self.bouton_confirmer.setEnabled(autorisees)

        self.bouton_annuler.setEnabled(autorisees)

    def autoriser_confirmation_depot(self, autorisee):

        self.bouton_confirmer.setEnabled(autorisee)

    def autoriser_confirmation_billet(self, autorisee):

        self.bouton_billet.setEnabled(autorisee)

    def zone_libre(self):

        return self.securite.isChecked()

    def reinitialiser_zone(self):

        self.securite.setChecked(False)
