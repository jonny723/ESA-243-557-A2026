#include "gestion_led.h"

// SPI1 est défini et initialisé dans main.c.
// extern permet d'utiliser ce même périphérique ici.
extern SPI_HandleTypeDef hspi1;



#define NOMBRE_LED 15
#define NOMBRE_PLACES 7

// Correspondance entre les places et les LED.
static const uint8_t led_par_place[NOMBRE_PLACES] = {
    1, 3, 5, 7, 9, 11, 13
};

// Couleurs mémorisées : rouge, vert, bleu.
static uint8_t couleurs_places[NOMBRE_PLACES][3] = {0};
static uint8_t couleur_eclairage[3] = {0};

// Gestion du clignotement.
static uint8_t clignotement_places[NOMBRE_PLACES] = {0};
static uint8_t phase_allumee = 1;
static uint32_t dernier_clignotement = 0;

static void envoyer_leds(void)
{
    // Début : 4 octets à zéro.
    // Données : 4 octets par LED.
    // Fin : 4 octets à 0xFF.
    uint8_t trame[4 + 4 * NOMBRE_LED + 4] = {0};

    // 1. Préparer les 15 LED et l'éclairage du bas.
    for (uint8_t i = 0; i < NOMBRE_LED; i++)
    {
        uint16_t position = 4 + 4 * i;

        // En-tête obligatoire : 111 + luminosité 3 sur 31.
        trame[position] = 0xE3;

        // Les indices pairs correspondent aux LED du bas.
        if (i % 2 == 0)
        {
            trame[position + 1] = couleur_eclairage[2]; // Bleu
            trame[position + 2] = couleur_eclairage[1]; // Vert
            trame[position + 3] = couleur_eclairage[0]; // Rouge
        }
    }

    // 2. Préparer les sept LED des places.
    for (uint8_t p = 0; p < NOMBRE_PLACES; p++)
    {
        uint16_t position = 4 + 4 * led_par_place[p];

        // Pendant la phase éteinte, laisser la couleur à zéro.
        // L'en-tête 0xE3 reste présent et la couleur mémorisée
        // dans couleurs_places n'est pas modifiée.
        if (clignotement_places[p] && !phase_allumee)
        {
            continue;
        }

        trame[position + 1] = couleurs_places[p][2]; // Bleu
        trame[position + 2] = couleurs_places[p][1]; // Vert
        trame[position + 3] = couleurs_places[p][0]; // Rouge
    }

    // 3. Terminer par quatre octets à 0xFF.
    for (uint8_t i = 0; i < 4; i++)
    {
        trame[sizeof(trame) - 4 + i] = 0xFF;
    }

    // 4. Transmettre la trame complète.
    if (HAL_SPI_Transmit(&hspi1, trame, sizeof(trame), 100)
        != HAL_OK)
    {
        Error_Handler();
    }
}
// Modifier une place, numérotée de 1 à 7.
// Les autres places et l'éclairage conservent leurs couleurs.
 void regler_place(uint8_t numero_place,
                         uint8_t rouge,
                         uint8_t vert,
                         uint8_t bleu)
{
    if (numero_place < 1 || numero_place > NOMBRE_PLACES)
    {
        return;
    }

    uint8_t place = numero_place - 1;

    couleurs_places[place][0] = rouge;
    couleurs_places[place][1] = vert;
    couleurs_places[place][2] = bleu;

    envoyer_leds();
}


// Modifier les huit LED d'éclairage ensemble.
// Les couleurs des places sont conservées.
 void regler_eclairage(uint8_t rouge,
                             uint8_t vert,
                             uint8_t bleu)
{
    couleur_eclairage[0] = rouge;
    couleur_eclairage[1] = vert;
    couleur_eclairage[2] = bleu;

    envoyer_leds();
}




// Activer ou désactiver le clignotement d'une place.
// actif : 0 = couleur fixe, 1 = clignotement.
 void regler_clignotement(uint8_t numero_place,
                                uint8_t actif)
{
    if (numero_place < 1 || numero_place > NOMBRE_PLACES)
    {
        return;
    }

    clignotement_places[numero_place - 1] = (actif != 0);
    envoyer_leds();
}


// À appeler régulièrement dans la boucle principale.
 void actualiser_clignotement(void)
{
    uint32_t maintenant = HAL_GetTick();
    uint32_t ecoule = maintenant - dernier_clignotement;

    if (ecoule >= 500U)
    {
        // Conserver le rythme même si un passage est retardé.
        uint32_t intervalles = ecoule / 500U;
        dernier_clignotement += intervalles * 500U;

        if (intervalles % 2U != 0U)
        {
            phase_allumee = !phase_allumee;
            envoyer_leds();
        }
    }
}

 void initialiser_leds(void)
 {
     // Effacer les couleurs et les modes des sept places.
     for (uint8_t p = 0; p < NOMBRE_PLACES; p++)
     {
         for (uint8_t composante = 0; composante < 3; composante++)
         {
             couleurs_places[p][composante] = 0;
         }

         clignotement_places[p] = 0;
     }

     // Éclairage initialement éteint.
     couleur_eclairage[0] = 0;
     couleur_eclairage[1] = 0;
     couleur_eclairage[2] = 0;

     phase_allumee = 1;
     dernier_clignotement = HAL_GetTick();

     envoyer_leds();
 }
