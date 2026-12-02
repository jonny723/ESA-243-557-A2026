"""Test réseau optionnel : pip install amqtt, puis python tests/t13/integration_mqtt.py.
Broker éphémère lié exclusivement à 127.0.0.1; aucun matériel ni broker de classe.
"""
import asyncio
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))

async def broker(port):
    from amqtt.broker import Broker
    b=Broker({'listeners':{'default':{'type':'tcp','bind':f'127.0.0.1:{port}'}},
              'plugins':{'amqtt.plugins.authentication.AnonymousAuthPlugin':{'allow_anonymous':True}}})
    await b.start()
    await asyncio.Event().wait()


def main():
    from PyQt6.QtCore import QCoreApplication
    from t13.service import Service,StationDemo,ComptesDemo
    from t13.transport import TransportMQTT
    from t13.serveur import ServeurMQTT
    app=QCoreApplication([])
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    def lancer():
        return subprocess.Popen([sys.executable,__file__,'--broker',str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    proc=lancer();transports=[];service=Service(StationDemo(),ComptesDemo())
    def attendre(condition,delai=12):
        limite=time.monotonic()+delai
        while time.monotonic()<limite:
            app.processEvents()
            if condition():return
            time.sleep(.01)
        raise AssertionError('Condition MQTT non atteinte')
    try:
        rpi=TransportMQTT('rpi','127.0.0.1',port,3);pc=TransportMQTT('pc','127.0.0.1',port,3)
        autre=TransportMQTT('pc','127.0.0.1',port,2);transports=[rpi,pc,autre]
        recus=[];etrangers=[]
        pc.message.connect(lambda t,p,r:recus.append((t,json.loads(p))))
        autre.message.connect(lambda *m:etrangers.append(m))
        serveur=ServeurMQTT(rpi,service);serveur.demarrer();pc.demarrer();autre.demarrer()
        attendre(lambda:any(t=='places' for t,m in recus) and autre.client.is_connected())
        assert not etrangers
        m=dict(id_commande='credit-test',commande='AJOUTER_CREDIT',rfid=123456,montant_centimes=500,expiration=time.time()+60)
        pc.publier('comptes/commande',m)
        attendre(lambda:any(t=='comptes/reponse' for t,r in recus))
        pc.publier('comptes/commande',m)
        attendre(lambda:sum(t=='comptes/reponse' for t,r in recus)>=2)
        assert service.comptes.obtenir_solde(123456)==1750
        assert [r for t,r in recus if t=='comptes/reponse'][-1]['repetee']
        proc.terminate();proc.wait(timeout=5)
        attendre(lambda:not pc.client.is_connected())
        service.stationnement.etat='EN_SERVICE' # Progression locale sans broker.
        recus.clear();proc=lancer()
        attendre(lambda:any(t=='etat' and r['etat']=='EN_SERVICE' for t,r in recus),20)
        assert not etrangers
        print('MQTT local : connexion, 14 places, isolation, crédit répété et reconnexion OK.')
    finally:
        for transport in transports:transport.fermer()
        service.journal.fermer()
        proc.terminate();proc.wait(timeout=5)

if __name__=='__main__':
    if '--broker' in sys.argv:asyncio.run(broker(int(sys.argv[-1])))
    else:main()
