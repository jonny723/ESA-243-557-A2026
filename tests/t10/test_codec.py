import unittest
from rpi.communications.bras_can import encoder_commande, decoder_etat_bras
class CodecBrasTests(unittest.TestCase):
    def test_actions(self):
        for nom, action in [('arreter',0),('deployer',1),('retracter',2),('etat',3)]:
            self.assertEqual(encoder_commande(255,nom),bytes((255,action,0)))
    def test_invalide(self):
        for seq,action in [(-1,1),(256,1),(True,1),(0,True),(0,4),(0,'bad')]:
            with self.assertRaises(ValueError): encoder_commande(seq,action)
    def test_reponses(self):
        self.assertEqual(decoder_etat_bras(bytes((7,1,3,0))),(7,1,3,0))
        self.assertEqual(decoder_etat_bras(bytes((7,2,2,0))),(7,2,2,0))
        for data in [b'',b'123',bytes((1,9,0,0)),bytes((1,2,255,0))]:
            with self.assertRaises(ValueError): decoder_etat_bras(data)
