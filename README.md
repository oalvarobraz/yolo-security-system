# Robô Sentinela Inteligente - Visão Computacional em Tempo Real com YOLOv8 e Arduino

Um sistema de monitoramento de segurança industrial de alta performance e baixa latência desenvolvido em Python, OpenCV, YOLOv8 (Ultralytics) e Arduino C++.

---

## 📋 Sumário
1. [Visão Geral e Arquitetura](#-visão-geral-e-arquitetura)
2. [Estrutura do Projeto](#-estrutura-do-projeto)
3. [Especificação da Comunicação Serial](#-especificação-da-comunicação-serial)
4. [Requisitos do Sistema](#-requisitos-do-sistema)
5. [Instalação e Configuração (Ubuntu Linux)](#-instalação-e-configuração-ubuntu-linux)
6. [Firmware Arduino (Hardware)](#-firmware-arduino-hardware)
7. [Como Executar](#-como-executar)
8. [Estrutura dos Módulos Python](#-estrutura-dos-módulos-python)
9. [Plano de Otimização e Escalabilidade](#-plano-de-otimização-e-escalabilidade)

---

## 🏛 Visão Geral e Arquitetura

O **Robô Sentinela Inteligente** realiza vigilância contínua através da captura de frames via OpenCV, inferência de redes neurais profundas em tempo real com YOLOv8, filtragem seletiva de classes COCO de alta prioridade (`person` e `cell phone`), e acionamento de alertas por atuadores físicos gerenciados por um microcontrolador Arduino Uno/Nano.

```
+------------------+     BGR Frame      +------------------+
|  Câmera USB /    | -----------------> |  OpenCV Capture  |
|  Stream RTSP     |                    | (cv2.VideoCapture|
+------------------+                    +------------------+
                                                 |
                                                 v
+------------------+   Filtered Bounding+------------------+
|  Gerenciador de  | <----------------- |   YOLOv8 Engine  |
|  Alarme / Debounce|     Boxes & Conf   | (Ultralytics)    |
+------------------+                    +------------------+
         |
         | Event Trigger (A1 / A0 - State Change Only)
         v
+------------------+     UART USB       +------------------+
|  PySerial        | -----------------> |   Arduino Uno    |
|  Controller      |  /dev/ttyACM0      | (FSM non-block)  |
+------------------+                    +------------------+
                                                 |
                                                 v
                                        +------------------+
                                        | LED Pisca-Pisca  |
                                        | + Sirene Buzzer  |
                                        +------------------+
```

---

## 📁 Estrutura do Projeto

```
yolo-security-system/
├── main.py                # Orquestrador do loop de captura, inferência e alarme
├── detector.py            # Encapsulamento da inferência YOLOv8 e filtragem de classes
├── serial_controller.py   # Controlador Serial robusto com State-Tracker e Fallback Mock
├── config.py              # Parâmetros centralizados (Dataclasses PEP8)
├── utils.py               # Renderizador gráfico (Overlay GUI) e logging
├── requirements.txt       # Dependências de bibliotecas Python
├── models/                # Armazenamento de pesos do YOLOv8 (.pt)
│   └── yolov8n.pt
├── arduino/               # Código-fonte para a placa Arduino
│   └── sentinel.ino
├── logs/                  # Histórico de logs de auditoria (.log)
├── screenshots/           # Capturas de tela de eventos de intrusão (.jpg)
└── README.md              # Documentação completa
```

---

## 🔌 Especificação da Comunicação Serial

Para evitar o estouro de buffer (Buffer Overflow) e sobrecarga da UART na porta serial do Arduino, utilizou-se o **Padrão de Transição de Estado Orientado a Eventos** (Event-Driven State Transition).

### Protocolo:
- **`A1\n`**: Ativa Alarme. Transmitido **apenas uma vez** na transição `SEGURO -> ALARME`.
- **`A0\n`**: Desativa Alarme. Transmitido **apenas uma vez** na transição `ALARME -> SEGURO`.
- **`ACK`**: Confirmação retornada pelo Arduino no monitor Serial.

---

## ⚙️ Requisitos do Sistema

- **OS**: Ubuntu Linux 20.04 / 22.04 LTS (ou superior)
- **Python**: 3.9 - 3.11
- **Hardware Recomendado**:
  - Processador Intel i5/i7 ou AMD Ryzen (ou NVIDIA Jetson / Raspberry Pi 4/5)
  - Câmera USB Webcam ou Câmera IP RTSP
  - Arduino Uno ou Nano
  - LED Vermelho, Resistor 220Ω, Buzzer Ativo/Passivo 5V, Protoboard e Jumper Wires.

---

## 🚀 Instalação e Configuração (Ubuntu Linux)

### 1. Clonar repositório e criar ambiente virtual
```bash
cd /media/alvaro/HD1/yolo-security-system
python3 -m venv venv
source venv/bin/venv/activate
```

### 2. Instalar dependências Python
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configurar permissões da porta Serial no Linux
No Ubuntu Linux, o usuário precisa pertencer ao grupo `dialout` para acessar a porta `/dev/ttyACM0` ou `/dev/ttyUSB0`:
```bash
sudo usermod -a -G dialout $USER
```
*(Após o comando, faça logoff e login novamente).*

---

## 🎛 Firmware Arduino (Hardware)

### Montagem do Circuito:
- **LED Vermelho**: Anodo (+) no **Pino 13** do Arduino (com resistor 220Ω em série), Catodo (-) no **GND**.
- **Buzzer**: Terminal positivo (+) no **Pino 9** (PWM) do Arduino, Terminal negativo (-) no **GND**.

### Upload do Código:
1. Abra a IDE do Arduino (`arduino` ou `arduino-cli`).
2. Abra o arquivo `arduino/sentinel.ino`.
3. Selecione a placa **Arduino Uno** (ou Nano) e a porta `/dev/ttyACM0`.
4. Faça o Upload.

---

## 🏃 Como Executar

Com o ambiente virtual ativado e a câmera conectada:

```bash
python main.py
```

*Nota: Caso o Arduino não esteja conectado, o sistema detectará a indisponibilidade serial e entrará automaticamente em **MODO MOCK** (Simulação Serial), permitindo testes sem hardware físico.*

Para encerrar a aplicação, pressione a tecla **`q`** ou **`ESC`** na janela de exibição de vídeo, ou envie um sinal `Ctrl+C` no terminal.

---

## 📡 Otimização e Escalabilidade Futura

O Robô Sentinela foi projetado com desacoplamento arquitetural (Separation of Concerns):
- **MQTT / IoT Broker**: Integração fácil no `main.py` para publicar mensagens de alarme para Home Assistant ou AWS IoT Core.
- **Notificação Telegram / WhatsApp**: Envio automático da imagem salva em `screenshots/` via Bot do Telegram quando um evento `A1` for registrado.
- **Processamento Edge com TensorRT / OpenVINO**: Exportação do modelo YOLOv8 (`yolov8n.onnx` ou `yolov8n.engine`) para rodar a 60+ FPS em dispositivos embarcados como NVIDIA Jetson Nano/Orin.
