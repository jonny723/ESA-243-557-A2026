#ifndef MAIN_H
#define MAIN_H
#include <stdint.h>
#define __weak __attribute__((weak))
typedef enum {GPIO_PIN_RESET, GPIO_PIN_SET} GPIO_PinState;
#define MOTEUR_ENA_GPIO_Port 1
#define MOTEUR_IN1_GPIO_Port 2
#define MOTEUR_IN2_GPIO_Port 3
#define MOTEUR_ENA_Pin 1
#define MOTEUR_IN1_Pin 1
#define MOTEUR_IN2_Pin 1
void HAL_GPIO_WritePin(int port, int pin, GPIO_PinState value);
uint32_t HAL_GetTick(void);
#endif
