#include "stepper_driver.h"
#include <stddef.h>
#include <string.h>


static bool Stepper_StartMove(StepperDriver *motor,
                              int32_t steps)
{
    if (motor == NULL || motor->moving || steps == 0)
    {
        return false;
    }

    HAL_GPIO_WritePin(motor->dirPort,
                      motor->dirPin,
                      steps > 0 ? GPIO_PIN_SET : GPIO_PIN_RESET);

    motor->targetSteps = (steps > 0)
                         ? (uint32_t)steps
                         : (uint32_t)(-(int64_t)steps);

    motor->completedSteps = 0;
    motor->finished = false;

    __HAL_TIM_SET_COUNTER(motor->timer, 0);

    motor->moving = true;

    if (HAL_TIM_PWM_Start_IT(motor->timer,
                             motor->channel) != HAL_OK)
    {
        motor->moving = false;
        motor->fault = true;

        return false;
    }

    return true;
}


void Stepper_Init(StepperDriver *motor,
                  TIM_HandleTypeDef *timer,
                  uint32_t channel,
                  GPIO_TypeDef *dirPort,
                  uint16_t dirPin)
{
    if (motor == NULL)
    {
        return;
    }

    memset(motor, 0, sizeof(StepperDriver));

    motor->timer = timer;
    motor->channel = channel;

    motor->dirPort = dirPort;
    motor->dirPin = dirPin;

    motor->finished = true;
}


bool Stepper_SetFrequency(StepperDriver *motor,
                          uint32_t frequency)
{
    if (motor == NULL ||
        frequency == 0 ||
        motor->moving ||
        motor->queueCount != 0)
    {
        return false;
    }

    /* Timer counter frequency: 1 MHz. */
    uint32_t timerFrequency = 1000000;

    uint32_t period = timerFrequency / frequency;

    if (period < 10 || period > 65536)
    {
        return false;
    }

    __HAL_TIM_SET_AUTORELOAD(motor->timer,
                             period - 1);

    __HAL_TIM_SET_COMPARE(motor->timer,
                          motor->channel,
                          period / 2);

    __HAL_TIM_SET_COUNTER(motor->timer, 0);

    motor->timer->Instance->EGR = TIM_EGR_UG;

    __HAL_TIM_CLEAR_FLAG(motor->timer,
                         TIM_FLAG_UPDATE);

    motor->frequency = frequency;

    return true;
}


bool Stepper_Move(StepperDriver *motor, int32_t steps)
{
    if (motor == NULL ||
        motor->fault ||
        motor->frequency == 0 ||
        motor->queueCount >= STEPPER_QUEUE_SIZE)
    {
        return false;
    }

    if (steps == 0)
    {
        return true;
    }

    /* Add movement to the queue. */
    motor->queue[motor->queueTail] = steps;

    motor->queueTail =
        (motor->queueTail + 1) % STEPPER_QUEUE_SIZE;

    motor->queueCount++;

    motor->finished = false;

    return true;
}


void Stepper_Update(StepperDriver *motor)
{
    if (motor == NULL ||
        motor->fault ||
        motor->moving ||
        motor->queueCount == 0)
    {
        return;
    }

    /* Execute the next queued movement. */
    int32_t steps = motor->queue[motor->queueHead];

    if (Stepper_StartMove(motor, steps))
    {
        motor->queueHead =
            (motor->queueHead + 1) % STEPPER_QUEUE_SIZE;

        motor->queueCount--;
    }
    else
    {
        Stepper_Stop(motor);
        motor->fault = true;
    }
}


void Stepper_Stop(StepperDriver *motor)
{
    if (motor == NULL)
    {
        return;
    }

    HAL_TIM_PWM_Stop_IT(motor->timer,
                        motor->channel);

    motor->moving = false;
    motor->finished = false;

    /* Clear pending movements. */
    motor->queueHead = 0;
    motor->queueTail = 0;
    motor->queueCount = 0;
}


bool Stepper_IsMoving(const StepperDriver *motor)
{
    return motor != NULL && motor->moving;
}


bool Stepper_IsFinished(const StepperDriver *motor)
{
    return motor != NULL &&
           !motor->fault &&
           motor->finished &&
           !motor->moving &&
           motor->queueCount == 0;
}


uint32_t Stepper_GetCompletedSteps(const StepperDriver *motor)
{
    return motor != NULL ? motor->completedSteps : 0;
}


void Stepper_PulseFinishedIRQ(StepperDriver *motor,
                             TIM_HandleTypeDef *htim)
{
    if (motor == NULL ||
        htim != motor->timer ||
        !motor->moving)
    {
        return;
    }

    if ((motor->channel == TIM_CHANNEL_1 &&
         htim->Channel != HAL_TIM_ACTIVE_CHANNEL_1) ||

        (motor->channel == TIM_CHANNEL_2 &&
         htim->Channel != HAL_TIM_ACTIVE_CHANNEL_2) ||

        (motor->channel == TIM_CHANNEL_3 &&
         htim->Channel != HAL_TIM_ACTIVE_CHANNEL_3) ||

        (motor->channel == TIM_CHANNEL_4 &&
         htim->Channel != HAL_TIM_ACTIVE_CHANNEL_4))
    {
        return;
    }

    motor->completedSteps++;

    if (motor->completedSteps >= motor->targetSteps)
    {
        HAL_TIM_PWM_Stop_IT(motor->timer,
                            motor->channel);

        motor->finished = true;
        motor->moving = false;
    }
}
