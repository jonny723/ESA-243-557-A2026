"""Console de banc persistante SocketCAN. Une seule source de heartbeat RPi.
Lancement depuis rpi : python3 test_bras_can.py --interface can0 --banc-isole
Aucune commande de mouvement n'est envoyee au demarrage.
"""
import argparse
import select
import socket
import struct
import sys
import time
from communications.bras_can import (
    BRAS_CMD, BRAS_ETAT, ACTIONS, RESULTATS, POSITIONS,
    encoder_commande, decoder_etat_bras,
)
TRAME = struct.Struct("=IB3x8s")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interface", default="can0")
    parser.add_argument("--banc-isole", action="store_true",
                        help="autoriser les commandes sur mecanisme isole")
    args = parser.parse_args()
    if not hasattr(socket, "AF_CAN"):
        parser.error("SocketCAN exige Linux (Raspberry Pi).")
    if not args.banc_isole:
        parser.error("Essai de banc : preciser --banc-isole apres verification mecanique.")
    compteur = sequence = 0
    with socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW) as bus:
        bus.bind((args.interface,))
        bus.setblocking(False)
        def envoyer(identifiant, data):
            paquet = TRAME.pack(identifiant, len(data), data)
            if bus.send(paquet) != TRAME.size:
                raise OSError("Envoi CAN incomplet")
        print("Commandes : etat, deployer, retracter, arreter, stop, rearmer, synchro, quitter", flush=True)
        print("arreter = bras seul; stop = arret global verrouille.", flush=True)
        prochain_hb = time.monotonic()
        try:
            while True:
                now = time.monotonic()
                if now >= prochain_hb:
                    envoyer(0x040, bytes((compteur, 1)))
                    compteur = (compteur + 1) & 255
                    prochain_hb = now + 0.5
                prets, _, _ = select.select([bus, sys.stdin], [], [],
                                           max(0, prochain_hb-time.monotonic()))
                if bus in prets:
                    brut = bus.recv(TRAME.size)
                    if len(brut) == TRAME.size:
                        identifiant, dlc, data = TRAME.unpack(brut)
                        if identifiant == BRAS_ETAT and dlc == 4:
                            seq, resultat, pos, defaut = decoder_etat_bras(data[:dlc])
                            print(f"BRAS seq={seq} {RESULTATS[resultat]}, "
                                  f"position={POSITIONS[pos]}, defaut=0x{defaut:02X}", flush=True)
                        elif identifiant in (0x001, 0x010, 0x051):
                            print(f"CAN {identifiant:03X} {data[:dlc].hex(' ')}", flush=True)
                if sys.stdin in prets:
                    ligne = sys.stdin.readline()
                    if not ligne:
                        break
                    commande = ligne.strip().lower()
                    if commande == "quitter":
                        break
                    if commande in ACTIONS:
                        envoyer(BRAS_CMD, encoder_commande(sequence, commande))
                        print(f"Commande {commande}, seq={sequence}", flush=True)
                        sequence = (sequence + 1) & 255
                    elif commande == "stop":
                        envoyer(0x004, bytes((1, 6, 0)))
                    elif commande == "rearmer":
                        envoyer(0x050, bytes((sequence, 1)))
                        sequence = (sequence + 1) & 255
                    elif commande == "synchro":
                        envoyer(0x080, b"\x02")
                    elif commande:
                        print("Commande inconnue", flush=True)
        except KeyboardInterrupt:
            pass
        finally:
            # Quitter le banc arrete explicitement les moteurs et verrouille.
            try:
                envoyer(0x004, bytes((1, 6, 0)))
            except OSError:
                pass  # La perte de heartbeat declenchera l'arret local.

if __name__ == "__main__":
    main()
