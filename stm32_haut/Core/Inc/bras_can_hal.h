#ifndef BRAS_CAN_HAL_H
#define BRAS_CAN_HAL_H
#include "main.h"
#include <stdbool.h>
bool BrasCAN_HAL_Init(CAN_HandleTypeDef *hcan);
void BrasCAN_HAL_Update(void);
bool BrasCAN_HAL_EstSain(void);
#endif
