/*
 * sentinel.ino - Firmware C++ para Arduino Uno/Nano (Robô Sentinela Inteligente)
 *
 * Arquitetura baseada em Máquina de Estados Finita (FSM) e timing Não-Bloqueante com millis().
 * Recebe comandos via Serial da aplicação Python (A1 = Ativar Alarme, A0 = Desativar Alarme).
 */

// --- MAPEAMENTO DE PINOS HARDWARE ---
const int PIN_LED_RED = 13;   // LED Vermelho de Alerta (ou LED interno de teste)
const int PIN_BUZZER  = 9;    // Buzzer Ativo/Passivo (Pino PWM)

// --- ESTADOS DO SISTEMA (FSM) ---
enum SystemState {
  STATE_IDLE,    // Sistema Seguro: LED desligado, Buzzer desligado
  STATE_ALARM    // Sistema em Alerta: LED piscando rápido, Buzzer ativo
};

SystemState currentState = STATE_IDLE;

// --- VARIÁVEIS DE TIMING NÃO-BLOQUEANTE (millis) ---
unsigned long lastBlinkMillis = 0;
const unsigned long BLINK_INTERVAL = 100; // Intervalo do pisca-pisca (100ms ON / 100ms OFF)
bool ledState = LOW;

unsigned long lastBuzzerMillis = 0;
const unsigned long BUZZER_INTERVAL = 150; // Frequência de alternância de tom do buzzer
bool buzzerToggle = false;

// --- BUFFER DE COMUNICAÇÃO SERIAL ---
String inputBuffer = "";

void setup() {
  // Inicialização de Pinos
  pinMode(PIN_LED_RED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  
  digitalWrite(PIN_LED_RED, LOW);
  digitalWrite(PIN_BUZZER, LOW);
  
  // Inicialização Serial
  Serial.begin(9600);
  inputBuffer.reserve(32); // Reserva memória para evitar fragmentação de RAM no AVR
  
  // Confirmação de boot
  Serial.println("SENTINEL_ARDUINO_READY");
}

void loop() {
  // 1. Processar Comunicação Serial Recebida (Não-Bloqueante)
  readSerialData();
  
  // 2. Executar Máquina de Estados Finita (FSM)
  updateStateMachine();
}

/**
 * Lê os dados da porta Serial sem pausar ou bloquear a execução do loop principal.
 */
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

/**
 * Decodifica os comandos do protocolo serial A1 / A0.
 */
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
      // Reseta atuadores imediatamente ao desativar
      digitalWrite(PIN_LED_RED, LOW);
      noTone(PIN_BUZZER);
      digitalWrite(PIN_BUZZER, LOW);
      Serial.println("ACK: ALARM_OFF");
    }
  }
}

/**
 * Atualiza o comportamento dos atuadores com base no estado atual da FSM usando millis().
 */
void updateStateMachine() {
  unsigned long currentMillis = millis();

  switch (currentState) {
    case STATE_IDLE:
      // Garante atuadores em repouso
      digitalWrite(PIN_LED_RED, LOW);
      noTone(PIN_BUZZER);
      digitalWrite(PIN_BUZZER, LOW);
      break;

    case STATE_ALARM:
      // 1. Pisca-pisca rápido do LED Vermelho (100ms)
      if (currentMillis - lastBlinkMillis >= BLINK_INTERVAL) {
        lastBlinkMillis = currentMillis;
        ledState = !ledState;
        digitalWrite(PIN_LED_RED, ledState);
      }

      // 2. Acionamento de tom no Buzzer alternando frequência para som de sirene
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
