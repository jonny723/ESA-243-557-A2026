"""Protocole T13 sans dépendance Qt/MQTT. Appeler depuis un seul thread."""
import json
import sqlite3
import time
from uuid import uuid4

PLACES = [f'E{e}.{n}' for e in (1, 2) for n in range(1, 8)]
COMMANDES = ('METTRE_HORS_SERVICE', 'REMETTRE_EN_SERVICE', 'ARRET_IMMEDIAT', 'REINITIALISER')


class Refus(Exception):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


class Journal:
    """Intention durable avant l'effet; interruption => refus de rejouer aveuglément."""
    def __init__(self, fichier=':memory:'):
        self.db = sqlite3.connect(str(fichier))
        self.db.execute('CREATE TABLE IF NOT EXISTS commandes (id TEXT PRIMARY KEY, requete TEXT, reponse TEXT)')
        self.db.commit()

    def debut(self, identifiant, message):
        canon = json.dumps(message, sort_keys=True, ensure_ascii=False)
        row = self.db.execute('SELECT requete,reponse FROM commandes WHERE id=?', (identifiant,)).fetchone()
        if row:
            if row[0] != canon:
                raise Refus('ID_REUTILISE', 'Cet identifiant appartient à une autre demande.')
            if row[1] is None:
                raise Refus('RESULTAT_INCERTAIN', 'Interruption précédente : vérifier les comptes avant toute nouvelle tentative.')
            return json.loads(row[1])
        self.db.execute('INSERT INTO commandes VALUES (?,?,NULL)', (identifiant, canon))
        self.db.commit()
        return None

    def fin(self, identifiant, reponse):
        self.db.execute('UPDATE commandes SET reponse=? WHERE id=?', (json.dumps(reponse), identifiant))
        self.db.commit()

    def fermer(self):
        self.db.close()


class Service:
    def __init__(self, stationnement, comptes, journal=None):
        self.stationnement = stationnement
        self.comptes = comptes
        self.journal = journal or Journal()
        self.session = str(uuid4())

    def instantanes(self):
        contenu = self.stationnement.instantanes()
        return {topic: dict(data, version=1, session=self.session, horodatage=time.time(),
                            simulation=self.stationnement.simulation)
                for topic, data in contenu.items()}

    def traiter(self, suffixe, payload, retained=False):
        if suffixe not in ('commande', 'comptes/commande'):
            return None
        retour = 'commande/reponse' if suffixe == 'commande' else 'comptes/reponse'
        identifiant = None
        try:
            if len(payload) > 8192:
                raise Refus('MESSAGE_INVALIDE', 'Message trop volumineux.')
            m = json.loads(payload)
            if not isinstance(m, dict):
                raise ValueError('Objet JSON attendu')
            identifiant = m.get('id_commande')
            if not isinstance(identifiant, str) or not 1 <= len(identifiant) <= 128:
                identifiant = None
                raise Refus('ID_INVALIDE', 'id_commande doit être un texte non vide (128 caractères maximum).')
            if retained:
                raise Refus('COMMANDE_RETAINED', 'Une commande conservée par le broker est refusée.')
            nom = m.get('commande')
            admises = COMMANDES if suffixe == 'commande' else ('CONSULTER_SOLDE', 'AJOUTER_CREDIT')
            if nom not in admises:
                raise Refus('COMMANDE_INCONNUE', 'Commande inconnue pour ce topic.')
            expire = m.get('expiration')
            if type(expire) not in (int, float) or not time.time() < expire <= time.time() + 120:
                raise Refus('COMMANDE_EXPIREE', 'Expiration requise, dans les 120 prochaines secondes.')
            ancien = self.journal.debut(identifiant, dict(m, topic=suffixe))
            if ancien is not None:
                return retour, dict(ancien, repetee=True)
            try:
                if suffixe == 'commande':
                    data = self.stationnement.commander(nom, m)
                else:
                    rfid = m.get('rfid')
                    if type(rfid) is not int or rfid < 0:
                        raise Refus('RFID_INVALIDE', 'RFID attendu : entier positif ou nul.')
                    solde = self.comptes.obtenir_solde(rfid)
                    if solde is None:
                        raise Refus('COMPTE_INCONNU', 'Compte RFID inconnu.')
                    if nom == 'AJOUTER_CREDIT':
                        montant = m.get('montant_centimes')
                        if type(montant) is not int or montant <= 0:
                            raise Refus('MONTANT_INVALIDE', 'Le crédit doit être un entier strictement positif en centimes.')
                        self.comptes.ajouter_credit(rfid, montant, 'MQTT:' + identifiant)
                    data = {'rfid': rfid, 'solde_centimes': self.comptes.obtenir_solde(rfid)}
                reponse = dict(id_commande=identifiant, code='OK', acceptee=True, **data)
            except Refus as erreur:
                reponse = dict(id_commande=identifiant, code=erreur.code, acceptee=False, message=str(erreur))
            except Exception as erreur:
                # Ne pas marquer terminée une opération dont l'effet est incertain.
                return retour, dict(id_commande=identifiant, code='RESULTAT_INCERTAIN', acceptee=False,
                                    message=f'Vérification requise : {erreur}')
            self.journal.fin(identifiant, reponse)
            return retour, reponse
        except sqlite3.Error as erreur:
            return retour, dict(id_commande=identifiant, acceptee=False, code="STOCKAGE_INDISPONIBLE",
                                message="Journal indisponible : résultat à vérifier avant une nouvelle tentative.")
        except (ValueError, TypeError, UnicodeError, Refus) as erreur:
            return retour, dict(id_commande=identifiant, acceptee=False,
                                code=getattr(erreur, 'code', 'JSON_INVALIDE'), message=str(erreur))


class StationDemo:
    simulation = True

    def __init__(self):
        self.etat = 'HORS_SERVICE'
        self.places = dict(zip(PLACES, ['libre', 'occupe', 'libre', 'reserve', 'occupe', 'libre', 'libre',
                                      'libre', 'libre', 'occupe', 'libre', 'reserve', 'occupe', 'libre']))
        self.operation_confirmee = False
        self.defaut = False
        self.references_valides = True
        self.bras_retracte = True

    def commander(self, nom, message):
        if nom == 'ARRET_IMMEDIAT':
            self.etat = 'ARRET_VERROUILLE'
            self.operation_confirmee = False
        elif nom == 'REINITIALISER':
            if message.get('intervention_confirmee') is not True or self.defaut or not self.references_valides or not self.bras_retracte:
                raise Refus('SECURITE_NON_VALIDEE', 'Intervention, absence de défaut et références sûres requises.')
            if self.operation_confirmee:
                raise Refus('OPERATION_EN_COURS', 'Opération en cours.')
            self.etat = 'HORS_SERVICE'
        elif nom == 'REMETTRE_EN_SERVICE':
            if self.etat != 'HORS_SERVICE' or self.defaut or not self.references_valides or not self.bras_retracte:
                raise Refus('SYSTEME_NON_PRET', 'La borne doit être hors service, référencée et sans défaut.')
            self.etat = 'EN_SERVICE'
        elif nom == 'METTRE_HORS_SERVICE':
            if self.etat == 'ARRET_VERROUILLE':
                raise Refus('ARRET_VERROUILLE', 'Réinitialisation requise.')
            self.etat = 'MISE_HORS_SERVICE' if self.operation_confirmee else 'HORS_SERVICE'
            if not self.operation_confirmee:
                self.places = {k: 'libre' if v == 'reserve' else v for k, v in self.places.items()}
        return {'message': 'Commande acceptée en simulation; consulter l’état publié.'}

    def terminer_operation(self):
        """Inclut le retrait manuel en sortie : appeler seulement à sa fin."""
        self.operation_confirmee = False
        if self.etat == 'MISE_HORS_SERVICE':
            self.etat = 'HORS_SERVICE'

    def instantanes(self):
        return {
            'etat': {'etat': self.etat, 'commandes_disponibles': list(COMMANDES), 'source': 'Banc de démonstration'},
            'places': {'places': self.places, 'source': 'simulation'},
            'transactions': {'transactions': [
                {'transaction_id': 42, 'place': 'E1.5', 'etat': 'EN_STATIONNEMENT'},
                {'transaction_id': 41, 'place': 'E2.6', 'etat': 'EN_STATIONNEMENT'}],
                'statistiques': {'depots': 18, 'retraits': 12, 'recettes_centimes': 4250},
                'periode': 'aujourd’hui — simulation'},
            'anomalies': {'anomalies': [{'code': 'DEMO', 'message': 'Données simulées — aucune action physique.'}]}
        }


class ComptesDemo:
    def __init__(self):
        self.soldes = {123456: 1250}
        self.operations = set()

    def obtenir_solde(self, rfid):
        return self.soldes.get(rfid)

    def ajouter_credit(self, rfid, montant, operation):
        if operation not in self.operations:
            self.soldes[rfid] += montant
            self.operations.add(operation)
        return True
