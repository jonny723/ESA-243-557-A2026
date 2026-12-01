
from PyQt6.QtCore import pyqtSignal

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QGridLayout,
    QPushButton,
    QLabel
)


class PageReservation(QWidget):

    selection_demandee = pyqtSignal(str)
    annulation_demandee = pyqtSignal()
    confirmation_demandee = pyqtSignal()
    retour_demande = pyqtSignal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self.boutons = {}

        disposition = QVBoxLayout(self)

        disposition.addWidget(
            QLabel("Choisis une place")
        )

        self.bouton_confirmer = QPushButton(
            "Confirmer ma réservation"
        )

        self.bouton_confirmer.setEnabled(False)

        self.bouton_confirmer.clicked.connect(
            lambda checked=False:
            self.confirmation_demandee.emit()
        )

        disposition.addWidget(self.bouton_confirmer)

        grille = QGridLayout()

        disposition.addLayout(grille)

        for etage in range(1, 3):

            for numero in range(1, 8):

                place = f"E{etage}.{numero}"

                bouton = QPushButton(place)

                bouton.setMinimumSize(90, 70)

                bouton.clicked.connect(
                    lambda checked=False, p=place:
                    self.selection_demandee.emit(p)
                )

                self.boutons[place] = bouton

                grille.addWidget(
                    bouton,
                    etage - 1,
                    numero - 1
                )

        self.message = QLabel("Aucune réservation.")

        disposition.addWidget(self.message)

        self.bouton_annuler = QPushButton(
            "Annuler ma réservation"
        )

        self.bouton_annuler.setEnabled(False)

        self.bouton_annuler.clicked.connect(
            lambda checked=False:
            self.annulation_demandee.emit()
        )

        disposition.addWidget(self.bouton_annuler)

        retour = QPushButton("Retour à l’accueil")

        retour.clicked.connect(
            lambda checked=False:
            self.retour_demande.emit()
        )

        disposition.addWidget(retour)

    def afficher_places(self, places: dict):

        couleurs = {
            "libre": "#b9e8bd",
            "reserve": "#a9cfff",
            "occupe": "#ffb3b3",
            "maintenance": "#ffd29a",
            "defaut": "#fff29a"
        }

        for place, bouton in self.boutons.items():

            etat = places.get(place, "inconnu")

            couleur = couleurs.get(etat, "#dddddd")

            bouton.setText(f"{place}\n{etat}")

            bouton.setStyleSheet(
                f"background-color: {couleur}; color: black;"
            )

            bouton.setEnabled(etat == "libre")

    def afficher_message(self, texte: str):

        self.message.setText(texte)

    def autoriser_annulation(self, autorisee: bool):

        self.bouton_annuler.setEnabled(autorisee)

    def autoriser_confirmation(self, autorisee: bool):

        self.bouton_confirmer.setEnabled(autorisee)
