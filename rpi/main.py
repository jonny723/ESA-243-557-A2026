import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PyQt6.QtWidgets import QApplication, QLabel

from communications.recepteur_can import RecepteurCAN
from interface.interface_principale import InterfacePrincipale
from interface.navigation_transactions import NavigationTransactions
from interface.navigation_reservation import NavigationReservation
from modules.gestion_luminosite import GestionLuminosite
from modules.gestion_transactions import GestionTransactions
from modules.gestion_billets import GestionBillets
from communications.can_simule import CANSimule


def main():
    app = QApplication(sys.argv)
    fenetre = InterfacePrincipale()

    simulation = "--simuler-depot" in sys.argv
    dossier_test = TemporaryDirectory() if simulation else None
    fichier = (Path(dossier_test.name) / "transactions.csv" if simulation
               else os.getenv("FICHIER_TRANSACTIONS"))
    transactions = GestionTransactions(tarif_centimes_minute=25, fichier=fichier)
    navigation = NavigationTransactions(fenetre, transactions)
    transport = None
    if simulation:
        scenario = ("erreur" if "--impression-erreur" in sys.argv else
                    "silence" if "--impression-silence" in sys.argv else "succes")
        transport = CANSimule(scenario, fenetre)
        fenetre.accueil.layout().addWidget(
            QLabel(
                "SIMULATION : aucun billet imprime, aucune barriere reelle.\n"
                "Transactions temporaires; RFID du banc : 101."))
    else:
        gestion_luminosite = GestionLuminosite()
        interface_can = os.getenv("INTERFACE_CAN", "can0")
        try:
            transport = RecepteurCAN(interface_can, fenetre)
        except OSError as erreur:
            print(f"CAN indisponible sur {interface_can} : {erreur}")
        else:
            transport.luminosite_recue.connect(gestion_luminosite.traiter_luminosite)
            gestion_luminosite.consigne_calculee.connect(fenetre.afficher_luminosite)
            gestion_luminosite.consigne_calculee.connect(transport.envoyer_eclairage_borne)
        try:
            from modules.surveillance_radar import SurveillanceRadar
        except ImportError as erreur:
            print(f"Radar indisponible : {erreur}")
        else:
            radar = SurveillanceRadar(fenetre)
            radar.presence_detectee.connect(fenetre.signaler_activite)
            app.aboutToQuit.connect(radar.arreter)
            radar.demarrer()

    billets = GestionBillets(transport, fenetre)
    if transport is not None:
        transport.impression_etat_recu.connect(billets.traiter_etat_impression)
        app.aboutToQuit.connect(transport.fermer)

    depot = NavigationReservation(fenetre, transactions, billets)
    if not simulation:
        fenetre.accueil.layout().addWidget(QLabel("Dépôt sur banc : RFID 101 et barrière simulés."))

    if simulation:
        fenetre.show()
    else:
        fenetre.showFullScreen()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
