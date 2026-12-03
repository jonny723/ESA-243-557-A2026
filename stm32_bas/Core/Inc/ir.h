#ifndef IR_H
#define IR_H
#include <stdbool.h>
#include <stdint.h>

void IR_Init(void);
void IR_Task(void);
void IR_ForcerTransmission(void);
void IR_TraiterDemandeCAN(uint8_t cible);
bool IR_ObtenirPresence(uint8_t indice, bool *presence);

#endif
