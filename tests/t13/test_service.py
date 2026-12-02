import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from t13.service import Service, StationDemo, ComptesDemo, Journal

class Protocole(unittest.TestCase):
    def setUp(self):
        self.s=Service(StationDemo(),ComptesDemo())
        self.addCleanup(self.s.journal.fermer)

    def envoyer(self,nom,identifiant='abc',topic='commande',**champs):
        m=dict(commande=nom,id_commande=identifiant,expiration=time.time()+30,**champs)
        return self.s.traiter(topic,json.dumps(m).encode())[1]

    def test_credit_retransmis_et_collision(self):
        m=dict(commande='AJOUTER_CREDIT',id_commande='credit',expiration=time.time()+30,rfid=123456,montant_centimes=500)
        for _ in range(2):
            r=self.s.traiter('comptes/commande',json.dumps(m).encode())[1]
            self.assertTrue(r['acceptee'])
        self.assertEqual(self.s.comptes.obtenir_solde(123456),1750)
        m['montant_centimes']=1000
        self.assertEqual(self.s.traiter('comptes/commande',json.dumps(m).encode())[1]['code'],'ID_REUTILISE')

    def test_hors_service_differe(self):
        self.s.stationnement.etat='EN_SERVICE';self.s.stationnement.operation_confirmee=True
        self.assertTrue(self.envoyer('METTRE_HORS_SERVICE')['acceptee'])
        self.assertEqual(self.s.stationnement.etat,'MISE_HORS_SERVICE')
        self.s.stationnement.terminer_operation()
        self.assertEqual(self.s.stationnement.etat,'HORS_SERVICE')

    def test_arret_verrouille_et_rearmement(self):
        self.s.stationnement.operation_confirmee=True
        self.envoyer('ARRET_IMMEDIAT')
        self.assertEqual(self.s.stationnement.etat,'ARRET_VERROUILLE')
        self.assertFalse(self.envoyer('REMETTRE_EN_SERVICE','2')['acceptee'])
        self.assertFalse(self.envoyer('REINITIALISER','3')['acceptee'])
        self.assertTrue(self.envoyer('REINITIALISER','4',intervention_confirmee=True)['acceptee'])
        self.assertEqual(self.s.stationnement.etat,'HORS_SERVICE')
        self.assertFalse(self.s.stationnement.operation_confirmee)

    def test_references_et_defaut(self):
        for champ,val in [('references_valides',False),('bras_retracte',False),('defaut',True)]:
            st=StationDemo();setattr(st,champ,val);self.s.stationnement=st
            self.assertFalse(self.envoyer('REINITIALISER',champ,intervention_confirmee=True)['acceptee'])

    def test_messages_invalides(self):
        for payload in (b'{',b'[]',b'null',b'"texte"',b'\xff'):
            self.assertFalse(self.s.traiter('commande',payload)[1]['acceptee'])
        self.assertIsNone(self.s.traiter('autre',b'{}'))
        self.assertFalse(self.envoyer('INCONNUE')['acceptee'])
        self.assertFalse(self.envoyer('AJOUTER_CREDIT',topic='comptes/commande',rfid=123456,montant_centimes=True)['acceptee'])

    def test_retained_et_expiration(self):
        m=dict(commande='ARRET_IMMEDIAT',id_commande='r',expiration=time.time()+30)
        self.assertEqual(self.s.traiter('commande',json.dumps(m).encode(),True)[1]['code'],'COMMANDE_RETAINED')
        m['expiration']=time.time()-1
        self.assertEqual(self.s.traiter('commande',json.dumps(m).encode())[1]['code'],'COMMANDE_EXPIREE')
        self.assertEqual(self.s.stationnement.etat,'HORS_SERVICE')

    def test_journal_interruption(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'journal.sqlite';j=Journal(p);m={'test':1};j.debut('a',m);j.fermer()
            j=Journal(p)
            with self.assertRaisesRegex(Exception,'Interruption'):j.debut('a',m)
            j.fin('a',{'acceptee':True});j.fermer();j=Journal(p)
            self.assertEqual(j.debut('a',m),{'acceptee':True});j.fermer()

    def test_instantane_complet(self):
        data=self.s.instantanes()
        self.assertEqual(len(data['places']['places']),14)
        self.assertTrue(all(m['simulation'] for m in data.values()))
        self.assertTrue(all(m['session']==self.s.session for m in data.values()))

if __name__=='__main__':unittest.main()
