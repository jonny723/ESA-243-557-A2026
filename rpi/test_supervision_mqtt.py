"""Banc MQTT autonome. Aucun GPIO/CAN/CSV réel n'est utilisé."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QCoreApplication
from t13.service import Service, StationDemo, ComptesDemo
from t13.transport import TransportMQTT
from t13.serveur import ServeurMQTT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--broker', default='127.0.0.1')
    p.add_argument('--port', type=int, default=1883)
    p.add_argument('--equipe', type=int, default=3)
    args = p.parse_args()
    app = QCoreApplication(sys.argv)
    service = Service(StationDemo(), ComptesDemo())
    transport = TransportMQTT('rpi', args.broker, args.port, args.equipe)
    serveur = ServeurMQTT(transport, service)
    app.aboutToQuit.connect(serveur.fermer)
    serveur.demarrer()
    print('BANC SIMULÉ — RFID 123456 — ne pas lancer en même temps que rpi/main.py --mqtt.', flush=True)
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
