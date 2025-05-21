#include "my_library.h"

void setup() {
  // Liaison série
  Serial.begin(9600);
  while (!Serial); //needed for the teensy

  // 'c' pour config moteur, 't' pour test tachymetre, 'n' pour asservissement
  run_card = 'n';

  setup_pas_a_pas();

  if (run_card == 'c'){
    xrad = m.pi;
  }
}

void miseAJourPos(){
    // Asservissement en fonction des instructions de l'ordinateur
    // Récupération de la dernière instruction
    while (Serial.available()){
      read_float(&xrad);
    }

    // Asservissement du moteur pas à pas
    xtarget = m.XUSITo5160(xrad);
    //Serial.print("XTARGET: "); Serial.println(xtarget);
    m.setXTARGET(xtarget);
}


void loop() {
  if (run_card == 'c'){
    if (Serial.available()) {
      c = Serial.read();
      m.setXACTUAL(0);
      xtarget = m.XUSITo5160(-xrad);
      //Serial.print("XTARGET: "); Serial.println(xtarget);
      m.setXTARGET(xtarget);
      delay(1000); // pour observer le mouvement
    }
  }
  else if (run_card == 't'){
    // Récupération du nombre de steps comptés (algébriquement) depuis le début
    position = myEnc.read();
    write_int32(position);
    delay(10);
  }
  else if (run_card == 'n'){
    if (Serial.available()){
      run_card = Serial.read();
    }
  }
  else if (run_card == 'y'){  // La partie où l'asservissement est effectué

    // Récupération du nombre de steps comptés (algébriquement) depuis le début
    position = myEnc.read();
    write_int32(position);
    delay(10);

    // Appel toutes les secondes pour laisser le temps au moteur de réagir
    unsigned long currentMillis = millis();
    if (currentMillis - previousMillis >= interval) {
      previousMillis = currentMillis;
      miseAJourPos();
    }
  }
}
