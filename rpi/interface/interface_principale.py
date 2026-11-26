from PyQt6.QtCore import QEvent, Qt, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget, QLabel

from .pages import PageAccueil


class InterfacePrincipale(QMainWindow):
    def __init__(self, delai_veille_ms=30_000):
        super().__init__()
        self.setWindowTitle("ESA — Stationnement")
        self.resize(720, 440)
        self.setStyleSheet("""
            QMainWindow, QStackedWidget { background: #eff5f4; }
            QLabel { color: #153537; font-size: 18px; }
            QLabel#titre { font-size: 36px; font-weight: bold; }
            QPushButton { background: #165a57; color: white; border: 0;
                          border-radius: 8px; min-height: 52px; font-size: 20px; }
            QPushButton:pressed { background: #0b3938; }
            QWidget#veille { background: black; }
        """)
        self.pile = QStackedWidget()
        self.setCentralWidget(self.pile)
        self.pages = {}
        self.accueil = PageAccueil()

        self.label_luminosite = QLabel("Consigne de luminosité : en attente")
        self.accueil.layout().addWidget(self.label_luminosite)

        self.enregistrer_page("accueil", self.accueil)
        self.accueil.navigation_demandee.connect(self.afficher_page)

        self.veille = QWidget()
        self.veille.setObjectName("veille")
        self.veille.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.veille.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents)
        self.pile.addWidget(self.veille)

        self.transaction_active = False
        self.minuterie = QTimer(self)
        self.minuterie.setSingleShot(True)
        self.minuterie.setInterval(delai_veille_ms)
        self.minuterie.timeout.connect(self.entrer_en_veille)
        self.minuterie.start()
        QApplication.instance().installEventFilter(self)
        self.quitter = QShortcut(QKeySequence("Esc"), self)
        self.quitter.activated.connect(self.close)

    def enregistrer_page(self, nom, page):
        if nom in self.pages:
            raise ValueError(f"Page déjà enregistrée : {nom}")
        self.pages[nom] = page
        self.pile.addWidget(page)

    def afficher_page(self, nom):
        page = self.pages.get(nom)
        if page is not None:
            self.pile.setCurrentWidget(page)

    def afficher_accueil(self):
        self.afficher_page("accueil")

    def entrer_en_veille(self):
        if not self.transaction_active:
            self.pile.setCurrentWidget(self.veille)

    def signaler_activite(self):
        if self.pile.currentWidget() is self.veille:
            self.afficher_accueil()
        if not self.transaction_active:
            self.minuterie.start()

    def definir_transaction_active(self, active):
        self.transaction_active = active
        if active:
            self.minuterie.stop()
        self.signaler_activite()

    def eventFilter(self, objet, evenement):
        if evenement.type() in (QEvent.Type.TouchBegin, QEvent.Type.MouseButtonPress):
            if isinstance(objet, QWidget) and objet.window() is self:
                en_veille = self.pile.currentWidget() is self.veille
                self.signaler_activite()
                if en_veille:
                    evenement.accept()
                    return True
        return super().eventFilter(objet, evenement)

    def afficher_luminosite(self, pourcentage: int):
        self.label_luminosite.setText(f"Consigne de luminosité : {pourcentage} %")
