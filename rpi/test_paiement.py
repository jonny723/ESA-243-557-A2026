"""Test indépendant à lancer depuis le dossier rpi."""
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from modules.gestion_transactions import GestionTransactions


class ComptesSimules:
    def __init__(self):
        self.soldes = {101: 10, 202: 100}
        self.recus = {}
        self.perdre_reponse = False

    def verifier_debit(self, numero, carte, montant):
        return self.recus.get(numero) == (carte, montant)

    def debiter(self, numero, carte, montant, echeance):
        if numero in self.recus:
            return self.verifier_debit(numero, carte, montant)
        if time.time() >= echeance or self.soldes.get(carte, 0) < montant:
            return False
        self.soldes[carte] -= montant
        self.recus[numero] = (carte, montant)
        if self.perdre_reponse:
            raise TimeoutError("Réponse T02 perdue après le débit.")
        return True


def tester():
    comptes = ComptesSimules()
    with TemporaryDirectory() as dossier, patch("time.time", return_value=1000) as horloge:
        fichier = Path(dossier) / "transactions.csv"
        gestion = GestionTransactions(25, fichier, comptes=comptes)
        numero = gestion.creer_transaction("A1", 101)
        assert gestion.confirmer_rangement(numero, 1000)
        horloge.return_value = 1061
        assert gestion.demander_retrait(numero)["montant_centimes"] == 50
        assert not gestion.confirmer_paiement(numero, 101)
        assert comptes.soldes[101] == 10
        print("Carte 101 refusée : ses 10 ¢ sont conservés.")

        comptes.perdre_reponse = True
        try:
            gestion.confirmer_paiement(numero, 202)
        except TimeoutError:
            pass
        assert gestion.obtenir_transaction(numero)["etat"] == "SUSPENDUE"
        assert comptes.soldes[202] == 50
        print("Carte 202 débitée de 50 ¢, réponse perdue : transaction suspendue.")

        horloge.return_value = 1200
        gestion = GestionTransactions(25, fichier, comptes=comptes)
        assert gestion.confirmer_paiement(numero, 202)
        assert gestion.obtenir_transaction(numero)["etat"] == "PAYEE"
        assert gestion.confirmer_paiement(numero, 202)
        assert comptes.soldes[202] == 50
        print("T04 relancé : paiement confirmé, solde final de 50 ¢.")

        assert not gestion.confirmer_sortie(numero)
        assert gestion.commencer_retrait(numero)
        gestion = GestionTransactions(25, fichier, comptes=comptes)
        assert gestion.obtenir_transaction(numero)["etat"] == "RETRAIT_EN_COURS"
        horloge.return_value = 1205
        assert gestion.confirmer_sortie(numero)
        horloge.return_value = 1210
        assert gestion.confirmer_sortie(numero)
        assert gestion.obtenir_transaction(numero)["sortie"] == 1205
        assert gestion.obtenir_transaction(numero)["etat"] == "TERMINEE"
        assert gestion.calculer_montant(numero, 1210) == 50
        assert gestion.confirmer_paiement(numero, 202)
        assert comptes.soldes[202] == 50
        print("T12 simulé : retrait commencé, sortie confirmée, transaction terminée.")

        autre = gestion.creer_transaction("A2", 202)
        assert gestion.confirmer_rangement(autre, 1210)
        gestion.demander_retrait(autre)
        horloge.return_value = 1270
        assert not gestion.confirmer_paiement(autre, 202)
        assert not gestion.commencer_retrait(autre)
        assert not gestion.confirmer_sortie(autre)
        assert autre not in comptes.recus
        print("Délai expiré : aucun débit.")


if __name__ == "__main__":
    tester()
