#ifndef BRAS_H
#define BRAS_H
#include <stdint.h>
#include <stdbool.h>
/* Si ces types existent deja dans un en-tete commun, les inclure ici. */
typedef enum { MVT_REFUSE, MVT_ACCEPTE } MouvementDemarrage;
typedef enum { MVT_INACTIF, MVT_EN_COURS, MVT_TERMINE,
               MVT_INTERROMPU, MVT_DEFAUT } MouvementEtat;
typedef enum { BRAS_POSITION_INCONNUE, BRAS_RETRACTE_ESTIME,
               BRAS_DEPLOYE_ESTIME, BRAS_EN_MOUVEMENT } BrasPosition;
typedef enum { BRAS_DEFAUT_AUCUN=0, BRAS_DEFAUT_INTERVERROUILLAGE=1,
               BRAS_DEFAUT_EXTERNE=2 } BrasDefaut;
typedef struct {
    uint8_t pwmDeploiement;       /* Version DC : uniquement 100 %. */
    uint32_t dureeDeploiementMs;
    uint8_t pwmRetraction;
    uint32_t dureeRetractionMs;
} BrasConfiguration;
void Bras_Init(void);
MouvementDemarrage Bras_Deployer(void);
MouvementDemarrage Bras_Retracter(void);
void Bras_Arreter(void);
void Bras_Update(void);
MouvementEtat Bras_ObtenirEtat(void);
BrasPosition Bras_ObtenirPosition(void);
uint8_t Bras_ObtenirDefaut(void);
bool Bras_Configurer(const BrasConfiguration *configuration);
void Bras_SignalerDefaut(uint8_t code);
bool Bras_Rearmer(void); /* Efface le verrou; ne redemarre jamais. */
/* A implementer par l'application : autorisation locale + verrou mecanique.
   Par defaut false : aucun mouvement sans politique explicite.
   Appele dans la boucle principale, jamais depuis une interruption. */
bool Bras_MouvementAutorise(void);
#endif
