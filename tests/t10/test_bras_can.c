#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include "main.h"
#include "bras_can.h"
static uint32_t tick;
static bool conditions=true, confirmation=false;
static GPIO_PinState sorties[4];
static BrasCANTrame frames[100];
static unsigned count;
uint32_t HAL_GetTick(void) { return tick; }
void HAL_GPIO_WritePin(int port,int pin,GPIO_PinState v) {
 (void)pin; sorties[port]=v;
 if(sorties[1]) assert(sorties[2]!=sorties[3]);
}
bool BrasCAN_ConditionsLocales(void) {return conditions;}
bool BrasCAN_RearmementAutorise(void) {return confirmation && conditions;}
void BrasCAN_ApresRearmement(void) {confirmation=false;}
void BrasCAN_ArreterAutresMoteurs(void) {confirmation=false;}
static void drain(void) {
 count=0;
 while(BrasCAN_TxLire(&frames[count])) {
  BrasCAN_TxRetirer(); count++; assert(count<100);
 }
}
static void recv(uint16_t id,uint8_t dlc,uint8_t a,uint8_t b,uint8_t c) {
 BrasCANTrame t={.id=id,.dlc=dlc,.data={a,b,c}};
 BrasCAN_Recevoir(&t,tick);
}
static void hb(void) {recv(0x040,2,0,1,0);}
static void cmd(uint8_t seq,uint8_t action) {recv(0x120,3,seq,action,0);}
static void reset(void) {
 tick=0;conditions=true;confirmation=false;BrasCAN_Init(tick);drain();
 assert(!sorties[1]);
}
static BrasCANTrame *last(void) {assert(count);return &frames[count-1];}
static void expect(unsigned n,uint8_t seq,uint8_t result,uint8_t pos) {
 assert(n<count);assert(frames[n].id==0x220);assert(frames[n].dlc==4);
 assert(frames[n].data[0]==seq);assert(frames[n].data[1]==result);
 assert(frames[n].data[2]==pos);
}
int main(void) {
 reset();cmd(1,1);drain();expect(0,1,0,0);assert(!sorties[1]);
 hb();cmd(10,1);drain();expect(0,10,1,3);
 assert(sorties[1]&&sorties[2]&&!sorties[3]);
 cmd(11,2);drain();expect(0,11,0,3); // refuse sans voler seq10
 cmd(12,3);drain();expect(0,12,1,3); // lecture sans voler seq10
 cmd(10,1);drain();expect(0,10,1,3); // duplication sans redemarrer
 tick=1000;hb();BrasCAN_Update(tick);drain();
 tick=2000;hb();BrasCAN_Update(tick);drain();
 tick=2500;BrasCAN_Update(tick);drain();expect(0,10,2,2);assert(!sorties[1]);
 cmd(10,1);drain();expect(0,10,2,2);assert(!sorties[1]);
 cmd(13,2);drain();assert(sorties[1]&&!sorties[2]&&sorties[3]);
 cmd(14,0);drain();expect(0,13,3,0);expect(1,14,3,0);assert(!sorties[1]);
 cmd(15,1);drain();recv(0x004,3,1,6,0);drain();
 assert(BrasCAN_EstVerrouille());assert(!sorties[1]);assert(frames[0].data[0]==15);
 cmd(16,2);drain();expect(0,16,0,0);
 recv(0x050,2,17,1,0);drain();assert(last()->id==0x051 && last()->data[1]==0);
 confirmation=true;recv(0x050,2,18,1,0);drain();
 assert(last()->id==0x051 && last()->data[1]==1);assert(!sorties[1]);
 assert(!BrasCAN_EstVerrouille());assert(Bras_ObtenirPosition()==0);
 cmd(19,2);drain(); tick=4000;BrasCAN_Update(tick);drain();
 assert(BrasCAN_EstVerrouille());assert(!sorties[1]);
 assert(Bras_ObtenirDefaut()==BC_HEARTBEAT);
 hb();cmd(20,1);drain();assert(!sorties[1]); // retour heartbeat ne rearme pas
 reset();hb();cmd(1,1);drain();tick=1500;hb();drain();
 assert(BrasCAN_EstVerrouille());assert(!sorties[1]); // hb tardif verrouille
 reset();hb();recv(0x120,2,21,1,0);drain();expect(0,21,0,0);
 recv(0x120,3,22,9,0);drain();expect(0,22,0,0);
 recv(0x120,3,23,1,99);drain();expect(0,23,1,3); // reserve ignore
 conditions=false;BrasCAN_Update(tick);drain();assert(!sorties[1]);
 reset();hb();cmd(24,1);drain();BrasCAN_DefautTransport();drain();
 assert(BrasCAN_EstVerrouille());assert(!sorties[1]);
 reset();hb();cmd(25,1);drain();
 for(unsigned i=0;i<60;i++) cmd((uint8_t)i,3);
 assert(BrasCAN_EstVerrouille());assert(!sorties[1]); // saturation sure
 reset();tick=UINT32_MAX-100;hb();cmd(255,1);drain();
 tick+=1000;hb();BrasCAN_Update(tick);drain();
 tick+=1000;hb();BrasCAN_Update(tick);drain();
 tick+=500;BrasCAN_Update(tick);drain();expect(0,255,2,2);
 reset();recv(0x040,2,0,0,0);BrasCAN_Update(tick);drain();
 assert(!BrasCAN_EstVerrouille());cmd(1,1);drain();expect(0,1,0,0);
 reset();hb();recv(0x080,1,2,0,0);drain();expect(0,255,2,0);
 cmd(1,1);drain();BrasCAN_ArretLocal();drain();assert(!sorties[1]);
 assert(last()->id==0x001); // stop publie a tous
 puts("T10 CAN : tous les scenarios passent.");
}
