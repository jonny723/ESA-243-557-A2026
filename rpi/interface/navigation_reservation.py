"""Parcours de dépôt T03 sur banc simulé, avec création du vrai billet T04."""
from uuid import uuid4
from datetime import datetime

from PyQt6.QtCore import QObject, QTimer
from PyQt6.QtWidgets import QCheckBox, QPushButton

from interface.page_confirmation_depot import PageConfirmationDepot
from interface.page_reservation import PageReservation
from modules.autorisation_barriere import AutorisationBarriere
from modules.commande_barriere import CommandeBarriere
from modules.gestion_reservation import GestionReservation


class NavigationReservation(QObject):
    def __init__(self, fenetre, transactions, billets=None):
        super().__init__(fenetre)
        self.fenetre = fenetre
        self.transactions = transactions
        self.billets = billets
        self.sequence_billet = None
        self.session = None
        self.rfid = None
        self.numero = None
        self.barriere = CommandeBarriere()
        self.autorisation = AutorisationBarriere(self.barriere)
        places = {f"E{etage}.{n}": "libre" for etage in (1, 2) for n in range(1, 8)}
        places.update(transactions.places_actives())
        self.gestion = GestionReservation(places, self.creer_billet, self.conditions_banc)
        self.page = PageReservation()
        self.confirmation = PageConfirmationDepot()
        if self.billets is not None:
            self.billets.etat_modifie.connect(self.actualiser_impression)
        fenetre.enregistrer_page("reservation", self.page)
        fenetre.enregistrer_page("confirmation_depot", self.confirmation)
        self.securite = QCheckBox("Zone libre (simulation)")
        self.confirmation.layout().addWidget(self.securite)
        retour = QPushButton("Retour à l’accueil")
        self.page.layout().addWidget(retour)
        retour.clicked.connect(self.quitter)
        self.page.selection_demandee.connect(self.reserver)
        self.page.confirmation_demandee.connect(self.recapitulatif)
        self.page.annulation_demandee.connect(self.quitter)
        self.confirmation.annulation_demandee.connect(self.quitter)
        self.confirmation.confirmation_demandee.connect(self.confirmer)
        self.confirmation.billet_confirme.connect(self.remettre_billet)
        self.timer = QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.verifier_expiration)
        self.actualiser()

    def conditions_banc(self, place, session):
        return session == self.session and self.rfid is not None

    def creer_billet(self, place, session):
        if not self.conditions_banc(place, session):
            return None
        return self.transactions.creer_transaction(place, self.rfid)

    def actualiser(self):
        self.page.afficher_places(self.gestion.obtenir_places())
        active = self.session is not None and self.numero is None
        self.page.autoriser_annulation(active)
        self.page.autoriser_confirmation(active)
        self.confirmation.autoriser_actions(active)
        self.confirmation.autoriser_confirmation_billet(self.numero is not None)

    def reserver(self, place):
        if self.session is not None:
            self.page.afficher_message("Annule la réservation avant de choisir une autre place.")
            return
        session = str(uuid4())
        if self.gestion.reserver_place(place, session):
            self.session = session
            self.rfid = 101  # Carte du banc. T02 fournira le RFID réel.
            self.page.afficher_message(f"{place} réservée pour 60 secondes.")
            self.fenetre.definir_transaction_active(True)
            self.timer.start()
        self.actualiser()

    def verifier_expiration(self):
        if self.session is None:
            return
        self.gestion.expiration_reservation(self.session)
        if self.session not in self.gestion.reservations:
            self.reinitialiser()
            self.page.afficher_message("Réservation expirée. Choisis une place.")
            self.fenetre.afficher_page("reservation")

    def recapitulatif(self):
        self.verifier_expiration()
        if self.session is not None:
            place = self.gestion.reservations[self.session]["place"]
            self.confirmation.afficher_place(place)
            self.fenetre.afficher_page("confirmation_depot")

    def confirmer(self):
        if self.numero is not None:
            return
        self.verifier_expiration()
        if self.session is None:
            return
        try:
            numero = self.gestion.confirmer_depot(self.session)
        except (OSError, ValueError) as erreur:
            self.confirmation.afficher_message(f"Création du billet impossible : {erreur}")
            return
        if numero is None:
            self.verifier_expiration()
            self.confirmation.afficher_message("Dépôt refusé.")
            return
        self.numero = numero
        self.timer.stop()
        self.confirmation.afficher_message(f"Note ton numéro de billet : {numero:06d}")
        self.actualiser()
        if self.billets is not None:
            try:
                ligne = self.transactions.obtenir_transaction(numero)
                if ligne is None:
                    raise ValueError("Transaction introuvable apres creation.")
                # Meme date que T04, convertie en heure locale du RPi.
                self.sequence_billet = self.billets.demander_impression(
                    numero, ligne["place"], datetime.fromtimestamp(ligne["creation"]))
                self.actualiser_impression(self.sequence_billet, "")
            except (OSError, ValueError, RuntimeError) as erreur:
                self.confirmation.etat_impression.setText(
                    f"Impression indisponible : {erreur}. Note ton numero.")

    def actualiser_impression(self, sequence, etat):
        if sequence == self.sequence_billet and self.billets is not None:
            self.confirmation.etat_impression.setText(self.billets.message(sequence))

    def remettre_billet(self):
        if self.numero is None:
            return
        if not self.autorisation.demander_ouverture(self.numero, True, self.securite.isChecked()):
            self.confirmation.afficher_message(
                f"Billet {self.numero:06d}. Zone à valider avant l’ouverture simulée."
            )
            return
        print(f"Dépôt simulé | billet {self.numero:06d} | RFID {self.rfid}", flush=True)
        self.barriere.fermer()  # Fin du passage simulé.
        self.gestion.terminer_session(self.session)
        self.reinitialiser()
        self.fenetre.afficher_accueil()

    def reinitialiser(self):
        self.timer.stop()
        self.session = self.rfid = self.numero = None
        self.sequence_billet = None
        self.securite.setChecked(False)
        self.page.afficher_message("Choisis une place libre.")
        self.actualiser()
        self.fenetre.definir_transaction_active(False)

    def quitter(self):
        if self.numero is None:
            if self.session is not None:
                self.gestion.annuler_reservation(self.session)
            self.reinitialiser()
            self.fenetre.afficher_accueil()
