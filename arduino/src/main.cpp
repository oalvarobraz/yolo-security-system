/*
 * main.cpp - Firmware C++ adaptado para PlatformIO (Robô Sentinela Inteligente)
 *
 * Inclui obrigatoriamente <Arduino.h> e protótipos de funções exigidos pelo g++ compiler do PlatformIO.
 */

#include <Arduino.h>

// --- MAPEAMENTO DE PINOS HARDWARE ---
const int PIN_LED_RED = 13;   // LED Vermelho de Alerta
const int PIN_BUZZER  = 9;    // Buzzer Ativo/Passivo (Pino PWM)

// --- ESTADOS DO SISTEMA (FSM) ---
enum SystemState {
  STATE_IDLE,    // Sistema Seguro: LED desligado, Buzzer desligado
  STATE_ALARM    // Sistema em Alerta: LED piscando rápido, Buzzer ativo
};

SystemState currentState = STATE_IDLE;

// --- VARIÁVEIS DE TIMING NÃO-BLOQUEANTE (millis) ---
unsigned long lastBlinkMillis = 0;
const unsigned long BLINK_INTERVAL = 100; // 100ms ON / 100ms OFF
bool ledState = LOW;

unsigned long lastBuzzerMillis = 0;
const unsigned long BUZZER_INTERVAL = 150; // Alternância de tom
bool buzzerToggle = false;

// --- BUFFER DE COMUNICAÇÃO SERIAL ---
String inputBuffer = "";

// --- PROTÓTIPOS DE FUNÇÕES (Exigência do C++ / PlatformIO) ---
void readSerialData();
void processCommand(String cmd);
void updateStateMachine();

void setup() {
  pinMode(PIN_LED_RED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  
  digitalWrite(PIN_LED_RED, LOW);
  digitalWrite(PIN_BUZZER, LOW);
  
  Serial.begin(9600);
  inputBuffer.reserve(32);
  
  Serial.println("SENTINEL_PLATFORMIO_READY");
}

void loop() {
  readSerialData();
  updateStateMachine();
}

void readSerialData() {
  while (Serial.available() > 0) {
    char inChar = (char)Serial.read();
    
    if (inChar == '\n' || inChar == '\r') {
      inputBuffer.trim();
      if (inputBuffer.length() > 0) {
        processCommand(inputBuffer);
      }
      inputBuffer = "";
    } else {
      inputBuffer += inChar;
    }
  }
}

void processCommand(String cmd) {
  if (cmd == "A1") {
    if (currentState != STATE_ALARM) {
      currentState = STATE_ALARM;
      Serial.println("ACK: ALARM_ON");
    }
  } 
  else if (cmd == "A0") {
    if (currentState != STATE_IDLE) {
      currentState = STATE_IDLE;
      digitalWrite(PIN_LED_RED, LOW);
      noTone(PIN_BUZZER);
      digitalWrite(PIN_BUZZER, LOW);
      Serial.println("ACK: ALARM_OFF");
    }
  }
}

void updateStateMachine() {
  unsigned long currentMillis = millis();

  switch (currentState) {
    case STATE_IDLE:
      digitalWrite(PIN_LED_RED, LOW);
      noTone(PIN_BUZZER);
      digitalWrite(PIN_BUZZER, LOW);
      break;

    case STATE_ALARM:
      if (currentMillis - lastBlinkMillis >= BLINK_INTERVAL) {
        lastBlinkMillis = currentMillis;
        ledState = !ledState;
        digitalWrite(PIN_LED_RED, ledState);
      }

      if (currentMillis - lastBuzzerMillis >= BUZZER_INTERVAL) {
        lastBuzzerMillis = currentMillis;
        buzzerToggle = !buzzerToggle;
        
        if (buzzerToggle) {
          tone(PIN_BUZZER, 2000); // 2kHz
        } else {
          tone(PIN_BUZZER, 1200); // 1.2kHz
        }
      }
      break;
  }
}
