import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'rpi'))
from modules.gestion_transactions import GestionTransactions
from modules.gestion_comptes import GestionComptes
from modules.gestion_reservation import GestionReservation
from modules.supervision_mqtt import StationnementExistant
from t13.service import Service, Journal, PLACES

class Raccord(unittest.TestCase):
    def test_comptes_reels_isoles_et_redemarrage(self):
        with tempfile.TemporaryDirectory() as d:
            comptes=GestionComptes(d)
            comptes.fichiers.sauvegarder_comptes({'123456':1250})
            comptes.fichiers.fichier_operations.write_text('operation_id,rfid,type,montant\n')
            transactions=GestionTransactions(25,Path(d)/'transactions.csv')
            depot=SimpleNamespace(gestion=GestionReservation(dict.fromkeys(PLACES,'libre')))
            station=StationnementExistant(depot,transactions)
            p=Path(d)/'journal.sqlite';s=Service(station,comptes,Journal(p))
            m=dict(id_commande='id',commande='AJOUTER_CREDIT',rfid=123456,montant_centimes=500,expiration=time.time()+30)
            self.assertTrue(s.traiter('comptes/commande',json.dumps(m).encode())[1]['acceptee']);s.journal.fermer()
            s=Service(station,comptes,Journal(p))
            self.assertTrue(s.traiter('comptes/commande',json.dumps(m).encode())[1]['repetee'])
            self.assertEqual(comptes.obtenir_solde(123456),1750)
            m=dict(id_commande='arret',commande='ARRET_IMMEDIAT',expiration=time.time()+30)
            self.assertEqual(s.traiter('commande',json.dumps(m).encode())[1]['code'],'NON_RACCORDE')
            self.assertEqual(s.instantanes()['etat']['etat'],'INCONNU')
            self.assertEqual(len(s.instantanes()['places']['places']),14)
            s.journal.fermer()

if __name__=='__main__':unittest.main()
