from PyQt6.QtCore import QDateTime, QLocale, QTimer, pyqtSignal
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget


class PageAccueil(QWidget):
    navigation_demandee = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(12)
        layout.addWidget(QLabel("ESA  /  Cégep Limoilou"))
        self.horloge = QLabel()
        layout.addWidget(self.horloge)
        layout.addStretch()
        titre = QLabel("Stationnement")
        titre.setObjectName("titre")
        layout.addWidget(titre)
        for nom, texte in [("reservation", "Déposer un véhicule"),
                           ("paiement", "Récupérer un véhicule")]:
            bouton = QPushButton(texte)
            bouton.clicked.connect(lambda coche=False, page=nom: self.navigation_demandee.emit(page))
            layout.addWidget(bouton)
        layout.addStretch()
        self.minuterie = QTimer(self)
        self.minuterie.timeout.connect(self.actualiser_heure)
        self.minuterie.start(1000)
        self.actualiser_heure()

    def actualiser_heure(self):
        self.horloge.setText(QLocale("fr_CA").toString(
            QDateTime.currentDateTime(), "dddd d MMMM yyyy  •  HH:mm"))


class PageEssai(QWidget):
    retour_demande = pyqtSignal()

    def __init__(self, titre):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.addStretch()
        label = QLabel(titre)
        label.setObjectName("titre")
        layout.addWidget(label)
        layout.addWidget(QLabel("Page de démonstration"))
        retour = QPushButton("Retour à l’accueil")
        retour.clicked.connect(self.retour_demande.emit)
        layout.addWidget(retour)
        layout.addStretch()
