
"""Contrôleur T02 : distribution des lectures RFID."""

from PyQt6.QtCore import QObject, pyqtSlot


class ControleurRFID(QObject):

    def __init__(self, vue, depot, paiement,
                 source=None, parent=None):

        super().__init__(parent)

        self.vue = vue
        self.depot = depot
        self.paiement = paiement
        self.source = source

        self.vue.carte_simulee.connect(
            self.presenter_carte
        )

        if source is not None:

            source.carte_detectee.connect(
                self.presenter_carte
            )

            source.erreur.connect(
                self.signaler_erreur
            )

    @pyqtSlot(object)
    def presenter_carte(self, identifiant):

        if type(identifiant) is not int:
            return

        if not 0 <= identifiant < (1 << 40):
            return

        parcours = self.vue.parcours_actif()

        if parcours == "depot":

            self.depot.presenter_carte(identifiant)

        elif parcours == "paiement":

            self.paiement.presenter_carte(identifiant)

    @pyqtSlot(str)
    def signaler_erreur(self, message):

        self.vue.afficher_statut(message)

        print(message, flush=True)

    def demarrer(self):

        if self.source is not None and self.source.demarrer():

            self.vue.afficher_statut(
                "RFID disponible. Barrière encore simulée."
            )

    def arreter(self):

        if self.source is not None:

            self.source.arreter()
