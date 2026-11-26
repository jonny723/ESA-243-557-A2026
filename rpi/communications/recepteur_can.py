import socket
import struct

from PyQt6.QtCore import QObject, QSocketNotifier, pyqtSignal

from .billetterie_can import IMPRESSION_ETAT, decoder_etat
from .luminosite_can import ID_LUMINOSITE_ETAT, decoder_luminosite


# Format Linux d'une trame CAN classique :
# identifiant, longueur, 3 octets réservés, 8 octets de données.
TRAME_CAN = struct.Struct("=IB3x8s")


class RecepteurCAN(QObject):
    luminosite_recue = pyqtSignal(int)
    impression_etat_recu = pyqtSignal(int, int, int)

    def __init__(self, interface_can, parent=None):
        super().__init__(parent)
        if not hasattr(socket, "AF_CAN"):
            raise OSError("SocketCAN est disponible sur Linux; utiliser --simuler-depot sur Windows.")
        self.bus = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
        try:
            self.bus.bind((interface_can,))
            self.bus.setblocking(False)
        except OSError:
            self.bus.close()
            raise

        self.notification = QSocketNotifier(
            self.bus.fileno(), QSocketNotifier.Type.Read, self
        )
        self.notification.activated.connect(self.lire_trame)
        self.demander_synchronisation()

    def envoyer(self, identifiant, donnees):
        if not 0 <= identifiant <= 0x7FF or len(donnees) > 8:
            raise ValueError("Trame CAN classique standard invalide.")
        if self.bus.fileno() < 0:
            raise OSError("CAN ferme.")
        trame = TRAME_CAN.pack(identifiant, len(donnees), donnees)
        if self.bus.send(trame) != len(trame):
            raise OSError("Envoi CAN incomplet.")

    def demander_synchronisation(self):
        """Demande la mesure actuelle des capteurs au démarrage."""
        trame = TRAME_CAN.pack(0x080, 1, b"\x01")
        try:
            self.bus.send(trame)
        except OSError as erreur:
            print(f"Échec de la demande de synchronisation CAN : {erreur}")
    
    def lire_trame(self, *args):
        try:
            trame = self.bus.recv(TRAME_CAN.size)
        except BlockingIOError:
            return
        except OSError as erreur:
            print(f"Réception CAN interrompue : {erreur}")
            self.fermer()
            return

        if len(trame) != TRAME_CAN.size:
            return
        identifiant, longueur, donnees = TRAME_CAN.unpack(trame)
        if longueur > 8:
            return
        # Comparaisons exactes : les drapeaux RTR/ERR/EFF ne sont pas acceptes.
        if identifiant == IMPRESSION_ETAT:
            try:
                etat = decoder_etat(donnees[:longueur])
            except ValueError as erreur:
                print(f"Etat impression invalide : {erreur}")
                return
            self.impression_etat_recu.emit(*etat)
            return
        if identifiant != ID_LUMINOSITE_ETAT:
            return

        try:
            adc = decoder_luminosite(donnees[:longueur])
        except ValueError as erreur:
            print(f"Trame de luminosité invalide : {erreur}")
            return

        self.luminosite_recue.emit(adc)

    def fermer(self):
        self.notification.setEnabled(False)
        self.bus.close()