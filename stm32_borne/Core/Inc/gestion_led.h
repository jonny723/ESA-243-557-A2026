#ifndef GESTION_LED_H
#define GESTION_LED_H

#include "main.h"

// Préparer le module : toutes les LED éteintes.
void initialiser_leds(void);

// Commander une place locale, numérotée de 1 à 7.
// Valeurs rouge, vert et bleu : 0 à 255.
void regler_place(uint8_t numero_place,
                  uint8_t rouge,
                  uint8_t vert,
                  uint8_t bleu);

// Commander ensemble les huit LED d'éclairage.
void regler_eclairage(uint8_t rouge,
                      uint8_t vert,
                      uint8_t bleu);

// actif : 0 = fixe, 1 = clignotant à 1 Hz.
void regler_clignotement(uint8_t numero_place,
                         uint8_t actif);

// Appeler régulièrement dans la boucle principale.
void actualiser_clignotement(void);

#endif
