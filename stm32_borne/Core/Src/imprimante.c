#include "imprimante.h"
#include <stdio.h>
#include <string.h>

/* Une séquence par demande durant la session de la borne, comme sur le Pi. */
typedef enum { VIDE, PARTIEL, PRET, TRANSMISSION, FIN } Phase;
enum { REFUSE, VALIDE, ENVOYE_UART, ERREUR };
enum { FORMAT = 1, DELAI, PANNE_UART };

typedef struct {
    Phase phase;
    uint8_t cmd[8], date[7], repetition;
    uint8_t avec_cmd, avec_date, resultat, erreur, avis_validation, avis_final;
    uint32_t debut;
} Billet;

static Billet billets[256];
static int actif = -1;
static char papier[256];

static void terminer(Billet *b, uint8_t resultat, uint8_t erreur)
{
    b->phase = FIN;
    b->resultat = resultat;
    b->erreur = erreur;
    b->avis_final = 1;
}

static uint32_t numero(const uint8_t *c)
{
    return c[2] | ((uint32_t)c[3] << 8) | ((uint32_t)c[4] << 16) | ((uint32_t)c[5] << 24);
}

static int date_valide(const uint8_t *d)
{
    static const uint8_t jours[] = {31,28,31,30,31,30,31,31,30,31,30,31};
    if (d[1] > 99 || d[2] < 1 || d[2] > 12 || d[4] > 23 || d[5] > 59 || d[6] > 59)
        return 0;
    unsigned limite = jours[d[2]-1] + (d[2] == 2 && d[1] % 4 == 0);
    return d[3] >= 1 && d[3] <= limite;
}

void Imprimante_Recevoir(uint32_t id, const uint8_t *d, uint32_t longueur)
{
    if (!longueur || (id != 0x360 && id != 0x361))
        return;
    Billet *b = &billets[d[0]];
    if (b->phase == FIN) {
        if (id == 0x360 && longueur == 8 && b->avec_cmd && !memcmp(b->cmd,d,8))
            b->repetition |= 1;
        else if (id == 0x361 && longueur == 7 && b->avec_date && !memcmp(b->date,d,7))
            b->repetition |= 2;
        else {
            b->repetition = 0;
            terminer(b, REFUSE, FORMAT);
            return;
        }
        if (b->repetition == 3) {
            b->avis_final = 1;
            b->repetition = 0;
        }
        return;
    }
    if (b->phase == TRANSMISSION)
        return;
    if (b->phase == VIDE) {
        b->phase = PARTIEL;
        b->debut = HAL_GetTick();
    }
    if (id == 0x360) {
        if (longueur != 8 || d[1] != 1 || numero(d) < 1 || numero(d) > 999999 ||
            d[6] < 1 || d[6] > 14 || d[7] || (b->avec_cmd && memcmp(b->cmd,d,8))) {
            terminer(b, REFUSE, FORMAT);
            return;
        }
        memcpy(b->cmd, d, 8);
        b->avec_cmd = 1;
    } else {
        if (longueur != 7 || !date_valide(d) || (b->avec_date && memcmp(b->date,d,7))) {
            terminer(b, REFUSE, FORMAT);
            return;
        }
        memcpy(b->date, d, 7);
        b->avec_date = 1;
    }
    if (b->phase == PARTIEL && b->avec_date && b->avec_cmd) {
        b->phase = PRET;
        b->avis_validation = 1;
    }
}

static void envoyer_avis(CAN_HandleTypeDef *can, uint8_t seq, Billet *b)
{
    CAN_TxHeaderTypeDef h = {.StdId=0x230, .IDE=CAN_ID_STD, .RTR=CAN_RTR_DATA, .DLC=3};
    uint8_t d[8] = {seq, b->avis_validation ? VALIDE : b->resultat,
                     b->avis_validation ? 0 : b->erreur};
    uint32_t boite;
    if (HAL_CAN_GetTxMailboxesFreeLevel(can) && HAL_CAN_AddTxMessage(can,&h,d,&boite) == HAL_OK) {
        if (b->avis_validation)
            b->avis_validation = 0;
        else
            b->avis_final = 0;
    }
}

static void imprimer(UART_HandleTypeDef *uart, int seq, Billet *b)
{
    const uint8_t *d = b->date;
    unsigned long n = numero(b->cmd);
    unsigned p = b->cmd[6]-1;
    /* Code 128 jeu B : deux octets de sélection {B, puis six chiffres ASCII. */
    int taille = snprintf(papier,sizeof papier,
        "\x1b@" "\x1b\x61\x01" "STATIONNEMENT ESA\r\nBILLET DE STATIONNEMENT\r\n"
        "Transaction : %06lu\r\nPlace : E%u.%u\r\nDate : %02u/%02u/%04u\r\n"
        "Heure : %02u:%02u:%02u\r\n\r\n"
    	"\x1d\x48\x02\x1d\x68\x50\x1d\x77\x02\x1d\x6b\x49\x06%06lu"
        "\n\nConservez votre billet\n\n\n\n",n,1+p/7,1+p%7,d[3],d[2],2000+d[1],d[4],d[5],d[6],n);
    if (taille <= 0 || (size_t)taille >= sizeof papier ||
        HAL_UART_Transmit_IT(uart,(uint8_t *)papier,(uint16_t)taille) != HAL_OK) {
        terminer(b, ERREUR, PANNE_UART);
        return;
    }
    actif = seq;
    b->phase = TRANSMISSION;
    b->debut = HAL_GetTick();
}

void Imprimante_Update(CAN_HandleTypeDef *can, UART_HandleTypeDef *uart)
{
    uint32_t maintenant = HAL_GetTick();
    if (actif >= 0) {
        Billet *b = &billets[actif];
        if (uart->gState == HAL_UART_STATE_READY) {
            terminer(b, ENVOYE_UART, 0);
            actif = -1;
        } else if (maintenant - b->debut >= 1000U) {
            HAL_UART_AbortTransmit(uart);
            terminer(b, ERREUR, PANNE_UART);
            actif = -1;
        }
    }
    for (int i=0; i<256; ++i) {
        Billet *b = &billets[i];
        if ((b->phase == PARTIEL || b->phase == PRET) && maintenant - b->debut >= 3000U)
            terminer(b, ERREUR, DELAI);
        if (b->avis_validation || b->avis_final)
            envoyer_avis(can, (uint8_t)i, b);
        if (b->phase == PRET && actif < 0)
            imprimer(uart, i, b);
    }
}
uint8_t Imprimante_EstOccupee(void)
{
    return actif >= 0;
}
