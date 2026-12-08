#include "elevation_can.h"

static StepperDriver *axe;
static I2C_HandleTypeDef *bus_io;
static bool en_attente;
static uint8_t sequence_active, cible_active;

void ElevationCAN_Init(StepperDriver *moteur, I2C_HandleTypeDef *bus)
{
    axe = moteur;
    bus_io = bus;
    /* L'origine est demandée explicitement, après rétraction. */
}

bool ElevationCAN_Active(void)
{
    return en_attente || Ascenseur_DeplacementEnCours();
}

static void publier(uint8_t seq, uint8_t resultat, uint8_t erreur)
{
    uint8_t etage = 0xFF;
    uint8_t fiable = Ascenseur_LirePosition(&etage);
    uint8_t donnees[5] = {seq, resultat, etage, erreur, fiable};
    BrasCAN_PublierElevation(donnees);
}

void ElevationCAN_Update(void)
{
    Ascenseur_Update();
    if (!en_attente || Ascenseur_DeplacementEnCours()) return;
    en_attente = false;
    uint8_t etage;
    bool arrive = Ascenseur_LirePosition(&etage) && etage == cible_active;
    publier(sequence_active, arrive ? 2 : 4, arrive ? 0 : BC_CONDITIONS);
}

void ElevationCAN_Recevoir(const BrasCANTrame *t, bool autorise)
{
    if (t->dlc != 3 || t->data[0] == 0xFF) return;
    uint8_t seq = t->data[0], action = t->data[1], cible = t->data[2];
    if (action == 0 && cible == 0) {
        Ascenseur_Interrompre();
        if (en_attente) publier(sequence_active, 3, 0);
        en_attente = false;
        publier(seq, 2, 0);
        return;
    }
    if (action == 2 && cible == 0) {
        uint8_t etage;
        bool valide = Ascenseur_LirePosition(&etage) != 0;
        publier(seq, valide ? 2 : 0, valide ? 0 : BC_CONDITIONS);
        return;
    }
    /* Les mouvements courts bras déployé attendent l'intégration de la rotation. */
    if (action != 1 || cible > 2 || !autorise || ElevationCAN_Active() ||
        Bras_ObtenirPosition() != BRAS_RETRACTE_ESTIME || Bras_ObtenirDefaut()) {
        publier(seq, 0, BC_CONDITIONS);
        return;
    }
    uint8_t etage;
    bool accepte;
    if (!Ascenseur_LirePosition(&etage)) {
        if (cible != 0 || !Ascenseur_OrigineRequise()) {
            publier(seq, 0, BC_CONDITIONS);
            return;
        }
        Ascenseur_Init(axe, bus_io);
        accepte = Ascenseur_DeplacementEnCours() || Ascenseur_LirePosition(&etage);
    } else {
        accepte = Ascenseur_DemanderEtage(cible);
    }
    if (!accepte) {
        publier(seq, 0, BC_CONDITIONS);
        return;
    }
    sequence_active = seq;
    cible_active = cible;
    en_attente = true;
    publier(seq, 1, 0);
}
