#ifndef STEPPER_DRIVER_H
#define STEPPER_DRIVER_H

#include "stm32f4xx_hal.h"
#include <stdint.h>
#include <stdbool.h>

#define STEPPER_QUEUE_SIZE 16

typedef struct
{
    TIM_HandleTypeDef *timer;
    uint32_t channel;

    GPIO_TypeDef *dirPort;
    uint16_t dirPin;

    volatile bool moving;
    volatile bool finished;
    volatile bool fault;

    volatile uint32_t targetSteps;
    volatile uint32_t completedSteps;

    int32_t queue[STEPPER_QUEUE_SIZE];

    uint8_t queueHead;
    uint8_t queueTail;
    uint8_t queueCount;

    uint32_t frequency;

} StepperDriver;


void Stepper_Init(StepperDriver *motor,
                  TIM_HandleTypeDef *timer,
                  uint32_t channel,
                  GPIO_TypeDef *dirPort,
                  uint16_t dirPin);

bool Stepper_SetFrequency(StepperDriver *motor,
                          uint32_t frequency);

bool Stepper_Move(StepperDriver *motor, int32_t steps);

void Stepper_Update(StepperDriver *motor);

void Stepper_Stop(StepperDriver *motor);

bool Stepper_IsMoving(const StepperDriver *motor);

bool Stepper_IsFinished(const StepperDriver *motor);

uint32_t Stepper_GetCompletedSteps(const StepperDriver *motor);

void Stepper_PulseFinishedIRQ(StepperDriver *motor,
                             TIM_HandleTypeDef *htim);

#endif
