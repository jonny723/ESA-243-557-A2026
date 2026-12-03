/* Banc logiciel autonome : compiler avec ir.c, PAS ir_port.c. */
#include "ir.h"
#include "ir_config.h"
#include "ir_port.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint32_t tick;
static bool niveaux[IR_NB_CAPTEURS], erreur, initOK = true, canOK = true;
static uint8_t selection;
static unsigned changements, complets, defauts;
static uint16_t dernierID;
static uint8_t dernierDLC, dernierData[4];
static uint32_t dernierEvent;
uint32_t IR_Port_Millis(void) { return tick; }
bool IR_Port_Init(void) { return initOK; }
bool IR_Port_LancerLecture(uint8_t indice) { selection = indice; return true; }
IR_Lecture IR_Port_ConsulterLecture(bool *niveauHaut)
{
    if (erreur && selection == 0) return IR_LECTURE_ERREUR;
    *niveauHaut = niveaux[selection];
    return IR_LECTURE_OK;
}
void IR_Port_AnnulerLecture(void) {}
bool IR_Port_EnvoyerCAN(uint16_t id, uint8_t dlc, const uint8_t *data)
{
    if (!canOK) return false;
    dernierID = id; dernierDLC = dlc;
    memcpy(dernierData, data, dlc);
    if (id == IR_ID_CHANGEMENT) { ++changements; dernierEvent = tick; }
    else ++complets;
    return true;
}
void IR_Port_SignalerDefaut(IR_Defaut d, uint8_t i, bool actif)
{ (void)d; (void)i; if (actif) ++defauts; }
static void avancer(uint32_t ms) { while (ms--) { ++tick; IR_Task(); } }
static bool validite(void) { return dernierData[dernierDLC - 1] != 0; }
int main(void)
{
    bool p = true;
    IR_Init();
    assert(!IR_ObtenirPresence(0, &p));
    avancer(200);
    assert(complets == 1 && changements == 0 && validite());
#if IR_NB_CAPTEURS == 14
    assert(dernierID == 0x301 && dernierDLC == 4 && dernierData[0] == 0 && dernierData[1] == 0);
#else
    assert(dernierID == 0x311 && dernierDLC == 3 && dernierData[0] == 0);
#endif
    assert(IR_ObtenirPresence(0, &p) && !p);
    /* Une seule lecture aberrante n'est pas un changement confirme. */
    niveaux[0] = true; avancer(IR_NB_CAPTEURS * IR_INTERVALLE_MS); niveaux[0] = false; avancer(200);
    assert(changements == 0);
    uint32_t transition = tick;
    niveaux[IR_NB_CAPTEURS - 1] = true;
    avancer(200);
    assert(changements == 1 && dernierID == IR_ID_CHANGEMENT);
    assert(dernierData[0] == IR_NB_CAPTEURS - 1 && dernierData[1] == 1 && dernierData[2] == 1);
    assert(dernierEvent - transition <= 250);
    assert(IR_ObtenirPresence(IR_NB_CAPTEURS - 1, &p) && p);
    IR_TraiterDemandeCAN(IR_CIBLE == 1 ? 2 : 1); avancer(1); assert(complets == 1);
    IR_TraiterDemandeCAN(0xFF); avancer(1); assert(complets == 2 && changements == 1);
#if IR_NB_CAPTEURS == 14
    assert(dernierData[0] == 0 && dernierData[1] == 0x20 && dernierData[2] == 1);
#else
    assert(dernierData[0] == 1 && dernierData[1] == 1);
#endif
    avancer(60000); assert(complets == 3 && changements == 1);
    erreur = true; avancer(100);
    assert(!IR_ObtenirPresence(0, &p));
    assert(complets == 4 && !validite() && defauts > 0);
    erreur = false; avancer(200);
    assert(complets == 5 && validite() && changements == 1);
    /* Envoi CAN refuse : l'evenement doit rester en file. */
    canOK = false; niveaux[IR_NB_CAPTEURS - 1] = false; avancer(200);
    assert(changements == 1);
    canOK = true; avancer(1);
    assert(changements == 2 && dernierData[2] == 2);
    /* Initialisation en echec : snapshot non valide, puis reessai. */
    initOK = false; IR_Init(); avancer(1); assert(!validite());
    initOK = true; avancer(300); assert(validite());
    printf("STM32 %s : tests OK\n", IR_NB_CAPTEURS == 14 ? "Bas" : "Haut");
    return 0;
}
