unsigned char run_card;

// -----Teensy-----
#include <ADC.h>
ADC *adc = new ADC();
// ---Fin Teensy---

// -----Moteur pas a pas-----
#include <TMC5160BOBLib.h>
uint8_t CSpin = 10;
uint8_t ENpin = 15;
TMC5160Controller m = TMC5160Controller(CSpin, ENpin);
SPISettings settingsA(3000000, MSBFIRST, SPI_MODE3);//Speed can be changed, theorically, with int. clock, up to 4MHz
uint32_t amax, a1, d1, dmax, vmax, vstop, v1; //Ramp parameter, strongly recommended to refer p39 of the datasheet
char c;
int32_t xtarget = 0;//position goal in tmc5160 units
float xrad = 0; // position goal in units of the international system, here, 6.28 rad (one round)

unsigned long previousMillis = 0;
const long interval = 500; // 1000 ms = 1 seconde

void setup_pas_a_pas(){
  m.enable();//enable driver
  m.TMC5160_INTERNAL_CLOCK = 12180000; // it is advised to you an external clock, internal clock (theorically 12MHz) is not precise, this value has been tested with one TMC5160BOB, you
  // may determinate it with your own. 12000000 remains a good value if high precision is not required.
  m.setCLOCKSPEED(m.TMC5160_INTERNAL_CLOCK);//Set the clock, is only used for conversion USI to TMC5160 units.
  SPI.begin();
  m.setSPISettings(settingsA);//Call this first
  m.beQuiet();//silence mode (sc2)
  m.setDefaultCHOPCONF();//see datasheet. The values are // TOFF=3, HSTRT=4, HEND=1, TBL=2, CHM=0 (spreadCycle™). Good values for most applications
  m.setStepRes(STEP64);//Step resolution. Other available are STEP128, STEP64, STEP32, STEP16, STEP8, STEP4, STEP2 and FULLSTEP
  m.setDefaultPWMCONF();//see datasheet. The values are TMC default reset (datasheet p. 47). Good values for most applications
  m.setIHOLD(2);//Hold current from 0 t0 31 (more than an amp in this case).
  m.setIRUN(15);//Running current. from 0 to 31.
  m.setIHOLDDELAY(5);//See datasheet
  m.setTPOWERDOWN(1);//See datasheet
  m.setTPWMTHRS(500);//see datasheet : image of time elapsed between 2 microsteps above witch stealthchop2 is activated. under, spreadcycle is activated.


  amax = 10000;//Parameters for ramp, see datasheet and their limits. All value outside of the limits is not send to tmc5160.
  a1 = 2 * amax;
  d1 = a1;
  dmax = amax;
  vmax = 80000;
  v1 = (uint32_t)vmax / 2;
  vstop = 10; //never set to 0!!
  m.setTZEROWAIT(1);
  m.setAMAX(amax);//Settings parameters
  m.setA1(a1);
  m.setD1(d1);
  m.setAMAX(amax);
  m.setDMAX(dmax);
  m.setVMAX(vmax);
  m.setV1(v1);
  m.setVSTOP(vstop);
  m.setVSTART(0);
  m.configRAMPMODE(POSMODE);//Configuring to positionning mode
  m.setXACTUAL(0);//Let's say we are at the 0 position
  m.setXTARGET(0);//target 0 : dont move
  //m.setVMAX(0);
}
// ---Fin moteur pas a pas---

// -----Capteur de vitesse-----

#include <Encoder.h>
Encoder myEnc(0, 1);
int32_t position;

// ---Fin Capteur de vitesse---

// -----Fonction utiles-----
void write_uint32(uint32_t var){
  Serial.write((uint8_t *)&var, 4);
}

void write_int32(int32_t var){
  Serial.write((uint8_t *)&var, 4);
}

void read_int32(int32_t *var){
  uint8_t *pvar = (uint8_t *)var;
  for (uint8_t i = 0; i < 4; i++){
    *(pvar+i) = Serial.read();
  }
}

void write_uint16(uint16_t var){
  Serial.write((uint8_t *)&var, 2);
}

void write_float(float var){
  Serial.write((uint8_t *)&var, 4);
}

void read_uint32(uint32_t *var){
  uint8_t *pvar = (uint8_t *)var;
  for (uint8_t i = 0; i < 4; i++){
    *(pvar+i) = Serial.read();
  }
}

void read_float(float *var){
  uint8_t *pvar = (uint8_t *)var;
  for (uint8_t i = 0; i < 4; i++){
    *(pvar+i) = Serial.read();
  }
}

void read_uint16(uint16_t *var){
  uint8_t *pvar = (uint8_t *)var;
  for (uint8_t i = 0; i < 2; i++){
    *(pvar+i) = Serial.read();
  }
}

// ---Fin fonctions utiles---