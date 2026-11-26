"""Contrat T05 v1.6 : CAN classique, identifiants standard."""
from datetime import datetime
import re

IMPRESSION_CMD = 0x360
IMPRESSION_DATE = 0x361
IMPRESSION_ETAT = 0x230


def numero_place(place):
    """Convention locale : E1.1..E1.7 = 1..7; E2.1..E2.7 = 8..14.

    A faire valider par l'equipe avant integration sur le bus commun.
    """
    if type(place) is int and 1 <= place <= 14:
        return place
    if isinstance(place, str):
        match = re.fullmatch(r"E([12])\.([1-7])", place)
        if match:
            return (int(match[1]) - 1) * 7 + int(match[2])
    raise ValueError("Place invalide (E1.1 a E2.7, ou entier 1 a 14).")


def encoder_demande(sequence, transaction_id, place, horodatage):
    if type(sequence) is not int or not 0 <= sequence <= 255:
        raise ValueError("Sequence CAN invalide.")
    if type(transaction_id) is not int or not 1 <= transaction_id <= 999999:
        raise ValueError("Numero de transaction invalide.")
    place = numero_place(place)
    if not isinstance(horodatage, datetime) or not 2000 <= horodatage.year <= 2099:
        raise ValueError("Horodatage attendu : datetime de 2000 a 2099.")
    commande = (bytes([sequence, 1]) + transaction_id.to_bytes(4, "little")
                + bytes([place, 0]))
    date = bytes([sequence, horodatage.year - 2000, horodatage.month,
                  horodatage.day, horodatage.hour, horodatage.minute,
                  horodatage.second])
    return ((IMPRESSION_CMD, commande), (IMPRESSION_DATE, date))


def decoder_etat(donnees):
    if len(donnees) != 3:
        raise ValueError("IMPRESSION_ETAT doit contenir exactement 3 octets.")
    sequence, resultat, erreur = donnees
    if resultat not in (0, 1, 2, 3):
        raise ValueError("Resultat d'impression inconnu.")
    if resultat in (1, 2) and erreur != 0:
        raise ValueError("Etat de succes avec un code d'erreur non nul.")
    return sequence, resultat, erreur
