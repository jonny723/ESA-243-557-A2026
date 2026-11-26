"""Essai tactile de T04 à lancer depuis le dossier rpi."""
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from PyQt6.QtWidgets import QApplication, QPushButton

from interface.interface_principale import InterfacePrincipale
from interface.navigation_transactions import NavigationTransactions
from modules.gestion_transactions import GestionTransactions
from test_paiement import ComptesSimules


def main():
    app = QApplication(sys.argv)
    with TemporaryDirectory() as dossier:
        comptes = ComptesSimules()
        comptes.soldes.update({101: 0, 202: 10000})
        gestion = GestionTransactions(25, Path(dossier) / "transactions.csv", comptes=comptes)
        fenetre = InterfacePrincipale()
        navigation = NavigationTransactions(fenetre, gestion)

        for place, carte in [("A1", 101), ("A2", 202)]:
            billet = gestion.creer_transaction(place, carte)
            if not gestion.confirmer_rangement(billet, time.time()):
                raise RuntimeError("Échec de préparation du billet.")
            print(f"Billet {billet:06d} — carte simulée {carte}", flush=True)

        def simuler(carte):
            navigation.presenter_carte(carte)
            ligne = gestion.obtenir_transaction(navigation.numero)
            print(f"Carte {carte} | état {ligne['etat']} | solde {comptes.soldes[carte]} ¢", flush=True)

        for carte, texte in [(101, "Tester la carte 101 (vide)"), (202, "Tester la carte 202 (créditée)")]:
            bouton = QPushButton(texte)
            bouton.clicked.connect(lambda coche=False, numero=carte: simuler(numero))
            navigation.paiement.layout().addRow(bouton)

        fenetre.showFullScreen()
        return app.exec()


if __name__ == "__main__":
    sys.exit(main())
