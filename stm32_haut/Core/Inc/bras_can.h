#ifndef BRAS_CAN_H
#define BRAS_CAN_H
#include <stdint.h>
#include <stdbool.h>
#include "bras.h"
typedef struct { uint16_t id; uint8_t dlc; uint8_t data[8]; } BrasCANTrame;
/* Codes locaux provisoires a valider avec l'equipe, pas de nouveaux ID CAN. */
enum { BC_INVALIDE=0x10, BC_OCCUPE=0x11, BC_CONDITIONS=0x12,
       BC_HEARTBEAT=0x20, BC_TRANSPORT=0x21, BC_ARRET=0x22 };
void BrasCAN_Init(uint32_t maintenant);
void BrasCAN_Recevoir(const BrasCANTrame *trame, uint32_t maintenant);
void BrasCAN_Update(uint32_t maintenant);
void BrasCAN_DefautTransport(void);
void BrasCAN_ArretLocal(void);
bool BrasCAN_TxLire(BrasCANTrame *trame);
void BrasCAN_TxRetirer(void);
bool BrasCAN_EstVerrouille(void);
/* Hooks de l'application, appels dans le contexte de la boucle principale. */
bool BrasCAN_ConditionsLocales(void);
bool BrasCAN_RearmementAutorise(void);
void BrasCAN_ApresRearmement(void);
void BrasCAN_ArreterAutresMoteurs(void);
#endif
