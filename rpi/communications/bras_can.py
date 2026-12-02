"""Encodage T10 selon ESA CAN v1.6, sans dependance PyQt."""
BRAS_CMD = 0x120
BRAS_ETAT = 0x220
ACTIONS = {"arreter": 0, "deployer": 1, "retracter": 2, "etat": 3}
RESULTATS = {0: "refusee", 1: "acceptee", 2: "terminee",
             3: "interrompue", 4: "defaut"}
POSITIONS = {0: "inconnue", 1: "retractee estimee",
             2: "deployee estimee", 3: "en mouvement"}

def encoder_commande(sequence, action):
    if type(sequence) is not int or not 0 <= sequence <= 255:
        raise ValueError("Sequence attendue : entier 0 a 255.")
    if isinstance(action, str):
        if action not in ACTIONS:
            raise ValueError("Action bras inconnue.")
        action = ACTIONS[action]
    if type(action) is not int or action not in range(4):
        raise ValueError("Action attendue : 0 a 3.")
    return bytes((sequence, action, 0))

def decoder_etat_bras(donnees):
    if len(donnees) != 4:
        raise ValueError("BRAS_ETAT doit contenir 4 octets.")
    sequence, resultat, position, defaut = donnees
    if resultat not in RESULTATS or position not in POSITIONS:
        raise ValueError("Resultat ou position du bras invalide.")
    return sequence, resultat, position, defaut
