
"""Test du routage MVC du RFID."""

from PyQt6.QtCore import (
    QCoreApplication,
    QObject,
    pyqtSignal
)

from interface.controleur_rfid import ControleurRFID


class VueTest(QObject):

    carte_simulee = pyqtSignal(object)

    def __init__(self):

        super().__init__()

        self.parcours = None
        self.statut = None

    def parcours_actif(self):

        return self.parcours

    def afficher_statut(self, message):

        self.statut = message


class SourceTest(QObject):

    carte_detectee = pyqtSignal(object)

    erreur = pyqtSignal(str)

    def demarrer(self):

        return True

    def arreter(self):

        self.arretee = True


class NavigationTest:

    def __init__(self):

        self.cartes = []

    def presenter_carte(self, identifiant):

        self.cartes.append(identifiant)


def tester():

    app = (
        QCoreApplication.instance()
        or QCoreApplication([])
    )

    vue = VueTest()

    depot = NavigationTest()

    paiement = NavigationTest()

    source = SourceTest()

    controleur = ControleurRFID(
        vue,
        depot,
        paiement,
        source
    )

    carte = 73022979380

    # TEST 1 : Aucune page RFID active

    source.carte_detectee.emit(carte)

    assert not depot.cartes

    assert not paiement.cartes

    print("OK : Carte ignoree hors parcours RFID")

    # TEST 2 : Parcours depot

    vue.parcours = "depot"

    source.carte_detectee.emit(carte)

    assert depot.cartes == [carte]

    assert not paiement.cartes

    print("OK : Routage vers le depot")

    # TEST 3 : Parcours paiement

    vue.parcours = "paiement"

    vue.carte_simulee.emit(carte)

    assert depot.cartes == [carte]

    assert paiement.cartes == [carte]

    print("OK : Routage vers le paiement")

    # TEST 4 : Identifiant invalide

    vue.carte_simulee.emit(-1)

    assert paiement.cartes == [carte]

    print("OK : Identifiant invalide ignore")

    # TEST 5 : Demarrage

    controleur.demarrer()

    assert "disponible" in vue.statut

    print("OK : Demarrage RFID")

    # TEST 6 : Gestion des erreurs

    source.erreur.emit("Lecteur deconnecte")

    assert vue.statut == "Lecteur deconnecte"

    print("OK : Transmission des erreurs")

    # TEST 7 : Arret

    controleur.arreter()

    assert source.arretee

    print("OK : Arret du lecteur")

    print("\nTous les tests du controleur ont reussi.")


if __name__ == "__main__":

    tester()
