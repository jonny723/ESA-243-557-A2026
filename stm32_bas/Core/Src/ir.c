#include "ir.h"
#include "ir_config.h"
#include "ir_port.h"
#include <string.h>

#define IR_FILE_MAX 32u
#define IR_INDICE_GLOBAL 0xFFu

typedef struct {
    bool valide, presence, candidat, defaut, instable;
    uint8_t repetitions;
    uint32_t derniereLecture, debutInstable;
} Capteur;
typedef struct { uint8_t indice, presence, compteur; } Evenement;
static Capteur capteurs[IR_NB_CAPTEURS];
static Evenement file[IR_FILE_MAX];
static uint8_t tete, nombre, compteur, indice;
static bool materielPret, lectureEnCours, premierDepart;
static bool completDemande, completEnvoye, globalValide, defautFile;
static uint32_t debutLecture, dernierDepart, dernierComplet, dernierInit;

static bool TousValides(void)
{
    for (uint8_t i = 0; i < IR_NB_CAPTEURS; ++i)
        if (!capteurs[i].valide) return false;
    return true;
}
static void DefautLecture(uint8_t i)
{
    Capteur *c = &capteurs[i];
    c->valide = false;
    c->repetitions = 0;
    c->instable = false;
    if (!c->defaut) {
        c->defaut = true;
        completDemande = true;
        IR_Port_SignalerDefaut(IR_DEFAUT_LECTURE, i, true);
    }
}
static void AjouterEvenement(uint8_t i, bool p)
{
    if (IR_MODE_TEST) return;
    ++compteur; /* uint8_t : compteur cyclique 255 -> 0 */
    if (nombre == IR_FILE_MAX) {
        /* Perte d'evenements : un etat complet resynchronise le RPi. */
        tete = nombre = 0;
        completDemande = true;
        if (!defautFile) {
            defautFile = true;
            IR_Port_SignalerDefaut(IR_DEFAUT_FILE_CAN, IR_INDICE_GLOBAL, true);
        }
        return;
    }
    uint8_t pos = (uint8_t)((tete + nombre) % IR_FILE_MAX);
    file[pos] = (Evenement){i, (uint8_t)p, compteur};
    ++nombre;
}
static void Filtrer(uint8_t i, bool niveauHaut, uint32_t now)
{
    Capteur *c = &capteurs[i];
    bool p = (niveauHaut == (IR_PRESENCE_NIVEAU_HAUT != 0));
    c->derniereLecture = now;
    if (c->repetitions == 0 || c->candidat != p) {
        c->candidat = p;
        c->repetitions = 1;
    } else if (c->repetitions < IR_NB_CONFIRMATIONS) {
        ++c->repetitions;
    }
    if (c->repetitions < IR_NB_CONFIRMATIONS) {
        if (!c->instable && (!c->valide || p != c->presence)) {
            c->instable = true;
            c->debutInstable = now;
        }
        if (c->instable && (uint32_t)(now - c->debutInstable) >= IR_INSTABILITE_MAX_MS)
            DefautLecture(i);
        return;
    }
    c->instable = false;
    if (!c->valide) {
        c->valide = true;
        c->presence = p; /* acquisition initiale/revalidation : pas un evenement */
        if (c->defaut) {
            c->defaut = false;
            IR_Port_SignalerDefaut(IR_DEFAUT_LECTURE, i, false);
        }
    } else if (c->presence != p) {
        c->presence = p;
        AjouterEvenement(i, p);
    }
}
static void FinLecture(void)
{
    lectureEnCours = false;
    indice = (uint8_t)((indice + 1u) % IR_NB_BALAYAGE);
}
static void Acquisition(uint32_t now)
{
    if (!materielPret) {
        if ((uint32_t)(now - dernierInit) < IR_REESSAI_INIT_MS) return;
        dernierInit = now;
        materielPret = IR_Port_Init();
        if (!materielPret) return;
        IR_Port_SignalerDefaut(IR_DEFAUT_MATERIEL, IR_INDICE_GLOBAL, false);
        premierDepart = true;
    }
    if (lectureEnCours) {
        bool niveauHaut = false;
        if ((uint32_t)(now - debutLecture) >= IR_TIMEOUT_LECTURE_MS) {
            IR_Port_AnnulerLecture();
            DefautLecture(indice);
            FinLecture();
        } else {
            IR_Lecture r = IR_Port_ConsulterLecture(&niveauHaut);
            if (r == IR_LECTURE_ATTENTE) return;
            if (r == IR_LECTURE_OK) Filtrer(indice, niveauHaut, now);
            else { IR_Port_AnnulerLecture(); DefautLecture(indice); }
            FinLecture();
        }
    }
    if (!premierDepart && (uint32_t)(now - dernierDepart) < IR_INTERVALLE_MS) return;
    premierDepart = false;
    dernierDepart = debutLecture = now;
    if (IR_Port_LancerLecture(indice)) lectureEnCours = true;
    else { DefautLecture(indice); FinLecture(); }
}
static bool EnvoyerComplet(void)
{
#if IR_NB_CAPTEURS == 14
    uint8_t d[4] = {0, 0, compteur, (uint8_t)globalValide};
    if (globalValide) {
        for (uint8_t i = 0; i < IR_NB_CAPTEURS; ++i)
            if (capteurs[i].presence) d[i / 8u] |= (uint8_t)(1u << (i % 8u));
    }
    return IR_Port_EnvoyerCAN(0x301u, 4, d);
#else
    uint8_t d[3] = {(uint8_t)(globalValide && capteurs[0].presence), compteur, (uint8_t)globalValide};
    return IR_Port_EnvoyerCAN(0x311u, 3, d);
#endif
}
void IR_Init(void)
{
    memset(capteurs, 0, sizeof capteurs);
    tete = nombre = compteur = indice = 0;
    lectureEnCours = completEnvoye = globalValide = defautFile = false;
    premierDepart = true;
    dernierInit = dernierComplet = dernierDepart = debutLecture = IR_Port_Millis();
    materielPret = IR_Port_Init();
    completDemande = !materielPret;
    if (!materielPret) IR_Port_SignalerDefaut(IR_DEFAUT_MATERIEL, IR_INDICE_GLOBAL, true);
}
void IR_Task(void)
{
    uint32_t now = IR_Port_Millis();
    for (uint8_t i = 0; i < IR_NB_CAPTEURS; ++i)
        if (capteurs[i].valide && (uint32_t)(now - capteurs[i].derniereLecture) >= IR_AGE_MAX_MS)
            DefautLecture(i);
    Acquisition(now);
    if (IR_MODE_TEST) return; /* aucun etat CAN fictif en essai individuel */
    bool v = TousValides();
    if (v != globalValide) { globalValide = v; completDemande = true; }
    if ((uint32_t)(now - dernierComplet) >= IR_PERIODE_CAN_MS) completDemande = true;
    /* Les evenements precedant un instantane sont envoyes dans l'ordre. */
    if (nombre != 0) {
        Evenement e = file[tete];
        uint8_t d[3] = {e.indice, e.presence, e.compteur};
        if (IR_Port_EnvoyerCAN(IR_ID_CHANGEMENT, 3, d)) {
            tete = (uint8_t)((tete + 1u) % IR_FILE_MAX);
            --nombre;
        }
        return;
    }
    if (completDemande || (!completEnvoye && globalValide)) {
        if (EnvoyerComplet()) {
            completDemande = false;
            completEnvoye = true;
            dernierComplet = now;
            if (defautFile) {
                defautFile = false;
                IR_Port_SignalerDefaut(IR_DEFAUT_FILE_CAN, IR_INDICE_GLOBAL, false);
            }
        }
    }
}
void IR_ForcerTransmission(void) { completDemande = true; }
void IR_TraiterDemandeCAN(uint8_t cible)
{
    if (cible == IR_CIBLE || cible == 0xFFu) IR_ForcerTransmission();
}
bool IR_ObtenirPresence(uint8_t i, bool *presence)
{
    if (i >= IR_NB_CAPTEURS || presence == 0 || !capteurs[i].valide) return false;
    *presence = capteurs[i].presence;
    return true;
}
