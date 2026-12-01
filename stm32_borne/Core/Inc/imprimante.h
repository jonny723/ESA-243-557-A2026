#ifndef IMPRIMANTE_H
#define IMPRIMANTE_H
#include "stm32f4xx_hal.h"

void Imprimante_Recevoir(uint32_t id, const uint8_t *donnees, uint32_t longueur);
void Imprimante_Update(CAN_HandleTypeDef *can, UART_HandleTypeDef *uart);
uint8_t Imprimante_EstOccupee(void);
#endif
