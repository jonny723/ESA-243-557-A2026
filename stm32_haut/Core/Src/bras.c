#include "bras.h"
#include "main.h"

static BrasConfiguration config = {100, 2500, 100, 2500};
static MouvementEtat etat = MVT_INACTIF;
static BrasPosition position = BRAS_POSITION_INCONNUE;
static BrasPosition cible = BRAS_POSITION_INCONNUE;
static uint8_t defaut;
static bool initialise;
static uint32_t debut, duree;

__weak bool Bras_MouvementAutorise(void) { return false; }

static void CouperMoteur(void)
{
    HAL_GPIO_WritePin(MOTEUR_ENA_GPIO_Port, MOTEUR_ENA_Pin, GPIO_PIN_RESET);
    HAL_GPIO_WritePin(MOTEUR_IN1_GPIO_Port, MOTEUR_IN1_Pin, GPIO_PIN_RESET);
    HAL_GPIO_WritePin(MOTEUR_IN2_GPIO_Port, MOTEUR_IN2_Pin, GPIO_PIN_RESET);
}

void Bras_Init(void)
{
    /* Appeler apres MX_GPIO_Init(), une fois au demarrage. */
    CouperMoteur();
    etat = MVT_INACTIF;
    position = cible = BRAS_POSITION_INCONNUE;
    defaut = 0;
    initialise = true;
}

bool Bras_Configurer(const BrasConfiguration *p)
{
    if (!p || etat == MVT_EN_COURS || p->pwmDeploiement != 100 ||
        p->pwmRetraction != 100 || p->dureeDeploiementMs == 0 ||
        p->dureeRetractionMs == 0 || p->dureeDeploiementMs > 300000UL ||
        p->dureeRetractionMs > 300000UL) return false;
    config = *p;
    return true;
}

static MouvementDemarrage Demarrer(bool deployer)
{
    if (!initialise || defaut || etat == MVT_EN_COURS ||
        !Bras_MouvementAutorise()) return MVT_REFUSE;
    CouperMoteur();
    cible = deployer ? BRAS_DEPLOYE_ESTIME : BRAS_RETRACTE_ESTIME;
    duree = deployer ? config.dureeDeploiementMs : config.dureeRetractionMs;
    HAL_GPIO_WritePin(MOTEUR_IN1_GPIO_Port, MOTEUR_IN1_Pin,
                     deployer ? GPIO_PIN_SET : GPIO_PIN_RESET);
    HAL_GPIO_WritePin(MOTEUR_IN2_GPIO_Port, MOTEUR_IN2_Pin,
                     deployer ? GPIO_PIN_RESET : GPIO_PIN_SET);
    debut = HAL_GetTick();
    etat = MVT_EN_COURS;
    position = BRAS_EN_MOUVEMENT;
    HAL_GPIO_WritePin(MOTEUR_ENA_GPIO_Port, MOTEUR_ENA_Pin, GPIO_PIN_SET);
    return MVT_ACCEPTE;
}

MouvementDemarrage Bras_Deployer(void) { return Demarrer(true); }
MouvementDemarrage Bras_Retracter(void) { return Demarrer(false); }

void Bras_Arreter(void)
{
    if (!initialise) return;
    CouperMoteur();
    if (etat == MVT_EN_COURS) {
        position = BRAS_POSITION_INCONNUE;
        etat = MVT_INTERROMPU;
    }
}

void Bras_SignalerDefaut(uint8_t code)
{
    if (!initialise) return;
    CouperMoteur();
    defaut = code ? code : BRAS_DEFAUT_EXTERNE;
    etat = MVT_DEFAUT;
    position = BRAS_POSITION_INCONNUE;
}

bool Bras_Rearmer(void)
{
    if (!initialise || etat == MVT_EN_COURS ||
        !Bras_MouvementAutorise()) return false;
    CouperMoteur();
    defaut = 0;
    etat = MVT_INACTIF;
    position = BRAS_POSITION_INCONNUE;
    return true;
}

void Bras_Update(void)
{
    if (etat != MVT_EN_COURS) return;
    if (!Bras_MouvementAutorise()) {
        Bras_SignalerDefaut(BRAS_DEFAUT_INTERVERROUILLAGE);
        return;
    }
    /* Soustraction non signee : supporte le debordement de HAL_GetTick(). */
    if ((uint32_t)(HAL_GetTick() - debut) >= duree) {
        CouperMoteur();
        position = cible; /* Estimation temporelle seulement. */
        etat = MVT_TERMINE;
    }
}

MouvementEtat Bras_ObtenirEtat(void) { return etat; }
BrasPosition Bras_ObtenirPosition(void) { return position; }
uint8_t Bras_ObtenirDefaut(void) { return defaut; }
