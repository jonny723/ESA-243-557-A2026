"""Fenêtre T13. --demo fonctionne sans réseau ni matériel."""
import argparse
import json
import sys
import time
from pathlib import Path
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QLineEdit, QDoubleSpinBox, QTextEdit,
    QMessageBox, QScrollArea, QSplitter)
from visuel import Banniere, Voiture
from t13.service import Service, StationDemo, ComptesDemo, PLACES

COULEURS = {'libre': '#35edce', 'occupe': '#ff779e', 'reserve': '#ffd075',
            'defaut': '#ff6f72', 'maintenance': '#bca1ff', 'inconnu': '#9098b9'}
NOMS = {'libre':'Libre','occupe':'Occupée','reserve':'Réservée','defaut':'Défaut',
        'maintenance':'Maintenance','inconnu':'Inconnue'}
STYLE = '''
QWidget { color:#f4f0ff; font-family:"Segoe UI"; font-size:13px; }
QMainWindow, QScrollArea, QWidget#contenu { background:#0b1025; }
QFrame#panneau { background:#151832; border:1px solid #584078; border-radius:14px; }
QLabel { background:transparent; border:0; }
QLabel#titre { color:#e0d8f4; font-size:14px; font-weight:700; }
QLabel#petit { color:#aaa7c6; font-size:11px; }
QPushButton { background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #644193,stop:1 #302653);
 border:1px solid #b481e7; border-radius:9px; padding:12px 15px; font-weight:600; }
QPushButton:hover { background:#784fa9; border-color:#f0c2ff; }
QPushButton:pressed { background:#30204c; }
QPushButton:disabled { color:#77778f; background:#202239; border-color:#41415b; }
QPushButton#arret { background:#9a214d; border-color:#ff6895; }
QPushButton#arret:hover { background:#c62d64; }
QPushButton#service { background:#14534f; border-color:#35edce; }
QLineEdit, QDoubleSpinBox { background:#0d1129; border:1px solid #62528d; border-radius:7px; padding:10px; }
QTextEdit { background:#0e142b; border:0; border-radius:8px; padding:6px; font-size:12px; }
QScrollArea { border:0; } QSplitter::handle { background:#0b1025; }
QMessageBox { background:#171b37; } QToolTip { background:#232844; color:white; border:1px solid #ab80d2; }
'''


def label(texte, nom=None):
    w=QLabel(texte)
    if nom:w.setObjectName(nom)
    return w


def panneau(titre):
    cadre=QFrame();cadre.setObjectName('panneau')
    layout=QVBoxLayout(cadre);layout.setContentsMargins(18,16,18,16);layout.setSpacing(12)
    layout.addWidget(label(titre,'titre'))
    return cadre,layout


class Place(QFrame):
    def __init__(self, nom):
        super().__init__();self.setMinimumWidth(83)
        box=QVBoxLayout(self);box.setContentsMargins(7,9,7,9);box.setSpacing(5)
        titre=label(nom);titre.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titre.setStyleSheet('font-size:16px;font-weight:700')
        box.addWidget(titre);self.voiture=Voiture();box.addWidget(self.voiture)
        self.etat=label('Inconnue');self.etat.setAlignment(Qt.AlignmentFlag.AlignCenter);box.addWidget(self.etat)
        self.actualiser('inconnu')

    def actualiser(self, etat):
        c=COULEURS.get(etat,COULEURS['inconnu'])
        self.setStyleSheet(f'Place {{background:#10152f;border:1px solid {c};border-radius:11px;}}')
        self.etat.setText(NOMS.get(etat,'Inconnue'));self.etat.setStyleSheet(f'color:{c};font-weight:600')
        self.voiture.couleur=c;self.voiture.update()


class Fenetre(QMainWindow):
    def __init__(self, args):
        super().__init__();self.args=args;self.transport=None;self.connecte=False
        self.derniers={};self.capacites=[];self.en_attente={};self.selection_compte=None
        self.service=Service(StationDemo(),ComptesDemo()) if args.demo else None
        self.setWindowTitle(f'ESA — Supervision • Équipe {args.equipe}');self.resize(1380,1000)
        self.setMinimumSize(960,650);self.setStyleSheet(STYLE)
        scroll=QScrollArea();scroll.setWidgetResizable(True);self.setCentralWidget(scroll)
        contenu=QWidget();contenu.setObjectName('contenu');scroll.setWidget(contenu)
        root=QVBoxLayout(contenu);root.setContentsMargins(20,16,20,16);root.setSpacing(14)
        root.addWidget(Banniere(args.equipe))
        ligne=QHBoxLayout();self.connexion=label('DÉMONSTRATION LOCALE' if args.demo else 'MQTT — CONNEXION…')
        self.connexion.setStyleSheet('color:#35edce;font-weight:700')
        ligne.addWidget(self.connexion);ligne.addStretch()
        ligne.addWidget(label('SANS MATÉRIEL • RFID 123456' if args.demo else f'{args.broker}:{args.port} • esa/Equipe_{args.equipe}/','petit'))
        root.addLayout(ligne)
        corps=QHBoxLayout();corps.setSpacing(14);root.addLayout(corps)
        parking,box=panneau('ÉTAT DES 14 PLACES');corps.addWidget(parking,4)
        self.compteurs=label('En attente des données…');self.compteurs.setStyleSheet('color:#35edce;font-size:16px')
        box.addWidget(self.compteurs);grille=QGridLayout();grille.setSpacing(10);box.addLayout(grille)
        self.places={}
        for i,nom in enumerate(PLACES):
            self.places[nom]=Place(nom);grille.addWidget(self.places[nom],i//7,i%7)
        self.source=label('Source : inconnue','petit');self.source.setWordWrap(True);box.addWidget(self.source)
        stats=QHBoxLayout();self.stats=[]
        for titre in ('DÉPÔTS','RETRAITS','RECETTES'):
            zone=QVBoxLayout();zone.addWidget(label(titre,'petit'));val=label('—');val.setStyleSheet('font-size:25px;font-weight:700')
            zone.addWidget(val);self.stats.append(val);stats.addLayout(zone)
        box.addLayout(stats);self.periode=label('Aujourd’hui','petit');box.addWidget(self.periode)
        droite=QVBoxLayout();corps.addLayout(droite,1)
        etat,eb=panneau('ÉTAT DE LA BORNE');droite.addWidget(etat)
        self.etat=label('INCONNU');self.etat.setWordWrap(True);self.etat.setStyleSheet('color:#ffd075;font-size:20px;font-weight:700');eb.addWidget(self.etat)
        trans,tb=panneau('TRANSACTIONS RÉCENTES');droite.addWidget(trans)
        self.transactions=QTextEdit();self.transactions.setReadOnly(True);self.transactions.setFixedHeight(120);tb.addWidget(self.transactions)
        anom,ab=panneau('ANOMALIES');droite.addWidget(anom)
        self.anomalies=QTextEdit();self.anomalies.setReadOnly(True);self.anomalies.setFixedHeight(75);ab.addWidget(self.anomalies)
        compte,cb=panneau('COMPTES RFID');root.addWidget(compte)
        cl=QHBoxLayout();cb.addLayout(cl)
        self.rfid=QLineEdit('123456' if args.demo else '');self.rfid.setPlaceholderText('Identifiant RFID');self.rfid.setMaximumWidth(190)
        cl.addWidget(self.rfid);self.consulter=QPushButton('Consulter');cl.addWidget(self.consulter)
        self.solde=label('Solde : —');self.solde.setStyleSheet('color:#35edce;font-size:19px;font-weight:700');cl.addWidget(self.solde,1)
        self.montant=QDoubleSpinBox();self.montant.setRange(.01,10000);self.montant.setDecimals(2);self.montant.setValue(5);self.montant.setSuffix(' $');cl.addWidget(self.montant)
        self.credit=QPushButton('Ajouter du crédit');cl.addWidget(self.credit)
        self.consulter.clicked.connect(lambda:self.commande_compte(False));self.credit.clicked.connect(lambda:self.commande_compte(True))
        self.rfid.textChanged.connect(self.changer_compte)
        commandes=QHBoxLayout();root.addLayout(commandes);self.boutons={}
        for nom,texte,style in [('METTRE_HORS_SERVICE','Mettre hors service',''),('REMETTRE_EN_SERVICE','Remettre en service','service'),
                                ('ARRET_IMMEDIAT','ARRÊT IMMÉDIAT','arret'),('REINITIALISER','Réinitialiser','')]:
            b=QPushButton(texte);b.setObjectName(style);b.clicked.connect(lambda checked=False,n=nom:self.commande_generale(n))
            self.boutons[nom]=b;commandes.addWidget(b)
        self.resultat=label('Prêt — les réponses aux commandes apparaîtront ici.');self.resultat.setWordWrap(True);root.addWidget(self.resultat)
        self.journal=QTextEdit();self.journal.setReadOnly(True);self.journal.setFixedHeight(55);root.addWidget(self.journal)
        self.pied=label('Démonstration : aucune action physique ni modification de compte réel.' if args.demo else 'En attente du Pi. Une connexion au broker seule ne confirme pas la présence du Pi.','petit');self.pied.setWordWrap(True);root.addWidget(self.pied)
        self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(500)
        if args.demo:
            self.connecte=True;self.actualiser_demo()
        else:
            from t13.transport import TransportMQTT
            self.transport=TransportMQTT('pc',args.broker,args.port,args.equipe,self)
            self.transport.message.connect(self.recevoir);self.transport.connexion.connect(self.connexion_changee);self.transport.demarrer()
        self.disponibilite()

    def changer_compte(self):
        self.selection_compte=None;self.solde.setText('Solde : —')

    def connexion_changee(self,ok,texte):
        self.connecte=ok;self.connexion.setText(texte.upper())
        self.connexion.setStyleSheet(f'color:{"#35edce" if ok else "#ff779e"};font-weight:700')
        if not ok:
            self.derniers={k:-999 for k in ('etat','places','transactions','anomalies')};self.changer_compte()
        self.disponibilite()

    def disponible(self):
        return self.connecte and time.monotonic()-self.derniers.get('etat',-999)<8

    def disponibilite(self):
        ok=self.disponible()
        for nom,b in self.boutons.items():
            b.setEnabled(ok and nom in self.capacites)
            b.setToolTip('Commande non raccordée sur ce Pi.' if ok and nom not in self.capacites else 'Commande validée par le Pi; arrêt logiciel, pas un arrêt matériel certifié.')
        self.consulter.setEnabled(ok);self.credit.setEnabled(ok and not any(v['commande']=='AJOUTER_CREDIT' for v in self.en_attente.values()))
        if not ok:
            self.etat.setText('INCONNU / HORS LIGNE')
            self.solde.setText('Solde : —')

    def actualiser_demo(self):
        for topic,m in self.service.instantanes().items():self.recevoir(topic,json.dumps(m).encode(),False)

    def recevoir(self,topic,payload,retained=False):
        try:
            m=json.loads(payload)
            if not isinstance(m,dict):return
            if topic.endswith('/reponse'):
                idc=m.get('id_commande');demande=self.en_attente.pop(idc,None)
                if demande is None:return
                texte=f'{demande["commande"]} : {m.get("code", "?")} — {m.get("message", "Réponse reçue")}'
                self.resultat.setText(texte);self.journal.append(texte)
                if m.get('acceptee') and 'solde_centimes' in m and str(m.get('rfid'))==self.rfid.text().strip():
                    self.solde.setText(f'Solde : {m["solde_centimes"]/100:.2f} $');self.selection_compte=m['rfid']
                self.disponibilite();return
            if topic not in ('etat','places','transactions','anomalies'):return
            if m.get('version')!=1:return
            if retained:return
            if topic=='etat':
                self.etat.setText(str(m.get('etat','INCONNU')).replace('_',' '));self.capacites=m.get('commandes_disponibles',[])
                if not isinstance(self.capacites,list):self.capacites=[]
                self.pied.setText(('SIMULATION • ' if m.get('simulation') else 'RPi • ')+str(m.get('source','')))
            elif topic=='places':
                places=m['places']
                if not isinstance(places,dict):return
                for nom,w in self.places.items():w.actualiser(places.get(nom,'inconnu'))
                self.compteurs.setText('   •   '.join(f'{sum(v==etat for v in places.values())} {texte}' for etat,texte in [('libre','libres'),('occupe','occupées'),('reserve','réservées')]))
                self.source.setText('Source : '+str(m.get('source','')))
            elif topic=='transactions':
                lignes=m.get('transactions',[])
                self.transactions.setPlainText('\n\n'.join(f'#{l.get("transaction_id", "?")}  ·  {l.get("place", "?")}\n{l.get("etat", "?")}' for l in lignes[:100]))
                stats=m.get('statistiques',{})
                for w,key in zip(self.stats,('depots','retraits','recettes_centimes')):
                    val=stats.get(key);w.setText('—' if val is None else f'{val/100:.2f} $' if key=='recettes_centimes' else str(val))
                self.periode.setText(str(m.get('periode','')))
            elif topic=='anomalies':
                self.anomalies.setPlainText('\n\n'.join(str(a.get('message','')) for a in m.get('anomalies',[])) or 'Aucune anomalie signalée')
            self.derniers[topic]=time.monotonic();self.disponibilite()
        except (ValueError,TypeError,KeyError,AttributeError):
            self.resultat.setText('Message MQTT invalide ignoré.')

    def envoyer(self,topic,nom,**champs):
        if not self.disponible():return
        m=dict(id_commande=str(uuid4()),commande=nom,expiration=time.time()+30,**champs)
        self.en_attente[m['id_commande']]=dict(m,envoyee=time.monotonic())
        self.resultat.setText(f'{nom} : attente de la réponse du Pi…')
        if self.service:
            reponse=self.service.traiter(topic,json.dumps(m).encode())
            self.recevoir(reponse[0],json.dumps(reponse[1]).encode());self.actualiser_demo()
        elif not self.transport.publier(topic,m):
            self.en_attente.pop(m['id_commande'],None);self.resultat.setText('Envoi impossible : MQTT déconnecté.')
        self.disponibilite()

    def commande_generale(self,nom):
        extra={}
        if nom=='REINITIALISER':
            choix=QMessageBox.question(self,'Réinitialiser','Confirmer l’intervention manuelle?\nLe Pi doit aussi vérifier les défauts et les références.\nAprès succès : HORS SERVICE, aucune reprise automatique.')
            if choix!=QMessageBox.StandardButton.Yes:return
            extra['intervention_confirmee']=True
        self.envoyer('commande',nom,**extra)

    def commande_compte(self,credit):
        texte=self.rfid.text().strip()
        if not texte.isascii() or not texte.isdecimal():
            self.resultat.setText('Entre un identifiant RFID numérique.');return
        rfid=int(texte);montant=round(self.montant.value()*100)
        if credit and QMessageBox.question(self,'Ajouter du crédit',f'Ajouter {montant/100:.2f} $ au compte {rfid}?')!=QMessageBox.StandardButton.Yes:return
        self.envoyer('comptes/commande','AJOUTER_CREDIT' if credit else 'CONSULTER_SOLDE',rfid=rfid,**({'montant_centimes':montant} if credit else {}))

    def tick(self):
        if self.service:self.actualiser_demo()
        self.disponibilite()
        for topic,instant in list(self.derniers.items()):
            if time.monotonic()-instant>8:
                if topic=='places':
                    for w in self.places.values():w.actualiser('inconnu')
                    self.compteurs.setText('Données des places périmées')
                elif topic=='transactions':
                    self.transactions.setPlainText('Données périmées — attente du Pi')
                    for w in self.stats:w.setText('—')
                elif topic=='anomalies':self.anomalies.setPlainText('État des anomalies inconnu — attente du Pi')
        for idc,m in list(self.en_attente.items()):
            if time.monotonic()-m['envoyee']>10:
                self.en_attente.pop(idc)
                texte=f'{m["commande"]} : réponse non reçue; résultat inconnu. Vérifier avant de refaire un crédit.'
                self.resultat.setText(texte);self.journal.append(texte)

    def closeEvent(self,event):
        if self.transport:self.transport.fermer()
        if self.service:self.service.journal.fermer()
        event.accept()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--demo',action='store_true');p.add_argument('--broker',default='10.50.86.13')
    p.add_argument('--port',type=int,default=1883);p.add_argument('--equipe',type=int,choices=range(1,6),default=3)
    p.add_argument('--capture',help='Capture PNG du vrai rendu Qt puis fermeture (mode démo uniquement).')
    args=p.parse_args()
    if args.capture and not args.demo:p.error('--capture exige --demo')
    app=QApplication(sys.argv);fenetre=Fenetre(args);fenetre.show()
    if args.capture:
        def capture():
            fenetre.grab().save(args.capture);fenetre.close();app.quit()
        QTimer.singleShot(600,capture)
    return app.exec()


if __name__=='__main__':sys.exit(main())
