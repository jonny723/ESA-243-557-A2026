import time
from modules.lecteur_rfid import LecteurRFID
from modules.gestion_comptes import GestionComptes

rfid = LecteurRFID()
gestion = GestionComptes()

print("En attente d'une carte RFID...")

try:
    while True:

        identifiant = rfid.lire_identifiant()

        if identifiant is not None:

            print("Carte :", identifiant)

            solde = gestion.obtenir_solde(identifiant)

            if solde is None:
                print("Carte inconnue")
            else:
                print(f"Solde : {solde / 100:.2f} $")

            print("-------------------------")

        time.sleep(0.01)

except KeyboardInterrupt:
    print("Fin du test")

finally:
    rfid.fermer()