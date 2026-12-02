import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import argparse
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'pc_supervision'))
from main import Fenetre
from PyQt6.QtWidgets import QApplication

class FenetreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.w=Fenetre(argparse.Namespace(demo=True,broker='127.0.0.1',port=1883,equipe=3))
        self.addCleanup(self.w.close)

    def test_demo_commandes_et_solde(self):
        self.w.commande_generale('REMETTRE_EN_SERVICE')
        self.assertEqual(self.w.etat.text(),'EN SERVICE')
        self.w.commande_generale('ARRET_IMMEDIAT')
        self.assertEqual(self.w.etat.text(),'ARRET VERROUILLE')
        self.w.commande_compte(False)
        self.assertIn('12.50',self.w.solde.text())
        self.assertEqual(len(self.w.places),14)

    def test_deconnexion_et_peremption(self):
        self.w.connexion_changee(False,'test')
        self.w.tick()
        self.assertFalse(self.w.credit.isEnabled())
        self.assertTrue(all(not b.isEnabled() for b in self.w.boutons.values()))
        # Démo republie automatiquement; vérifier le chemin hors démonstration.
        self.w.service.journal.fermer();self.w.service=None
        self.w.derniers={k:-999 for k in ('etat','places','transactions','anomalies')}
        self.w.tick()
        self.assertTrue(all(w.etat.text()=='Inconnue' for w in self.w.places.values()))
        self.assertEqual(self.w.solde.text(),'Solde : —')

    def test_message_malforme_ignore(self):
        self.w.recevoir('places',b'{');self.w.recevoir('etat',b'[]')
        self.assertEqual(len(self.w.places),14)

if __name__=='__main__':unittest.main()
