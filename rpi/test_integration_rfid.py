
"""Test d'intégration T02 et T04 sans matériel."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from modules.gestion_comptes import GestionComptes, ComptesT04
from modules.gestion_transactions import GestionTransactions


def tester():

    carte = 73022979380
    vide = 73022997442

    with TemporaryDirectory() as dossier, \
            patch("time.time", return_value=1000) as horloge:

        comptes = GestionComptes(dossier)

        comptes.fichiers.sauvegarder_comptes({
            str(carte): 3000,
            str(vide): 0
        })

        comptes.fichiers.fichier_operations.write_text(
            "operation_id,rfid,type,montant\n",
            encoding="utf-8"
        )

        transactions = GestionTransactions(
            25,
            Path(dossier) / "transactions.csv",
            comptes=ComptesT04(comptes)
        )

        # TEST 1 : Creation de la transaction

        numero = transactions.creer_transaction(
            "E1.1", carte
        )

        assert transactions.obtenir_transaction(numero)[
            "identifiant_rfid"
        ] == carte

        print("OK : Identification RFID 40 bits")

        # TEST 2 : Rangement

        assert transactions.confirmer_rangement(
            numero, 1000
        )

        print("OK : Rangement confirme")

        # TEST 3 : Tarification

        horloge.return_value = 1061

        assert transactions.demander_retrait(numero)[
            "montant_centimes"
        ] == 50

        print("OK : Montant du paiement")

        # TEST 4 : Carte inconnue

        assert not transactions.confirmer_paiement(
            numero, 999
        )

        print("OK : Carte inconnue refusee")

        # TEST 5 : Solde insuffisant

        assert not transactions.confirmer_paiement(
            numero, vide
        )

        assert comptes.obtenir_solde(vide) == 0

        print("OK : Solde insuffisant refuse")

        # TEST 6 : Paiement

        assert transactions.confirmer_paiement(
            numero, carte
        )

        assert comptes.obtenir_solde(carte) == 2950

        assert transactions.obtenir_transaction(numero)[
            "etat"
        ] == "PAYEE"

        print("OK : Paiement effectue")

        # TEST 7 : Double paiement

        assert transactions.confirmer_paiement(
            numero, carte
        )

        assert comptes.obtenir_solde(carte) == 2950

        assert len(
            comptes.fichiers.charger_operations()
        ) == 1

        print("OK : Aucun double debit")

        # TEST 8 : Expiration

        autre = transactions.creer_transaction(
            "E1.2", carte
        )

        assert transactions.confirmer_rangement(
            autre, 1061
        )

        horloge.return_value = 1122

        transactions.demander_retrait(autre)

        horloge.return_value = 1182

        assert not transactions.confirmer_paiement(
            autre, carte
        )

        assert comptes.obtenir_solde(carte) == 2950

        print("OK : Expiration du paiement")

        print("\nTous les tests ont reussi.")


if __name__ == "__main__":

    tester()
