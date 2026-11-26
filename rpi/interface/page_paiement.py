"""Affichage T04 du paiement. Le contrôleur appelle GestionTransactions."""
import math
import time

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QFormLayout, QLabel, QWidget

from modules.gestion_transactions import DELAI_PAIEMENT, ETATS_PAYES


class PagePaiement(QWidget):
    def __init__(self, gestion, parent=None):
        super().__init__(parent)
        self.gestion = gestion
        self.numero = None
        self.refus = False
        self.setWindowTitle("Paiement")
        formulaire = QFormLayout(self)
        self.transaction = QLabel()
        self.montant = QLabel()
        self.delai = QLabel()
        self.resultat = QLabel()
        self.resultat.setWordWrap(True)
        formulaire.addRow("Transaction", self.transaction)
        formulaire.addRow("Montant", self.montant)
        formulaire.addRow("Temps restant", self.delai)
        formulaire.addRow(self.resultat)
        self.minuterie = QTimer(self)
        self.minuterie.setInterval(250)
        self.minuterie.timeout.connect(self.actualiser)
        self.actualiser()

    def afficher_transaction(self, numero):
        self.numero = numero
        self.refus = False
        self.actualiser()

    def signaler_resultat(self, numero, accepte):
        if numero == self.numero:
            self.refus = not accepte
            self.actualiser()

    def actualiser(self):
        instant = time.time()
        self.transaction.setText("—" if self.numero is None else f"{self.numero:06d}")
        self.delai.setText("—")
        self.montant.setText("—")
        if self.numero is None:
            self.resultat.setText("Aucune transaction sélectionnée.")
            return
        try:
            ligne = self.gestion.obtenir_transaction(self.numero, instant)
            if ligne is None:
                self.resultat.setText("Transaction inconnue.")
                return
            etat = ligne["etat"]
            if etat == "PAIEMENT_EN_ATTENTE":
                reste = math.ceil(ligne["demande_retrait"] + DELAI_PAIEMENT - instant)
                self.delai.setText(f"{max(0, reste)} s")
                texte = ("Carte refusée. Présentez une autre carte." if self.refus
                         else "Présentez votre carte RFID.")
            elif etat in ETATS_PAYES:
                texte = "Paiement confirmé."
            elif etat == "SUSPENDUE":
                texte = "Paiement en attente de vérification."
            else:
                self.refus = False
                self.resultat.setText("Aucune demande de paiement en cours.")
                return
            montant = self.gestion.calculer_montant(self.numero, instant)
            self.montant.setText(f"{montant} ¢")
            self.resultat.setText(texte)
        except (OSError, ValueError, KeyError):
            self.resultat.setText("Données de paiement indisponibles.")

    def showEvent(self, evenement):
        super().showEvent(evenement)
        self.actualiser()
        self.minuterie.start()

    def hideEvent(self, evenement):
        self.minuterie.stop()
        super().hideEvent(evenement)
