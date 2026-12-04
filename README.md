# Smart Sentinel Robot - Real-Time Computer Vision with YOLOv8 and Arduino

A high-performance, low-latency industrial security monitoring system built with Python, OpenCV, YOLOv8 (Ultralytics) and Arduino C++.

---

## 📋 Table of Contents
1. [Overview and Architecture](#-overview-and-architecture)
2. [Project Structure](#-project-structure)
3. [Serial Communication Specification](#-serial-communication-specification)
4. [System Requirements](#-system-requirements)
5. [Installation and Setup (Ubuntu Linux)](#-installation-and-setup-ubuntu-linux)
6. [Arduino Firmware (Hardware)](#-arduino-firmware-hardware)
7. [How to Run](#-how-to-run)
8. [Python Module Structure](#-python-module-structure)
9. [Optimization and Scalability Plan](#-optimization-and-scalability-plan)

---

## 🏛 Overview and Architecture

The **Smart Sentinel Robot** performs continuous surveillance by capturing frames via OpenCV, running real-time deep neural network inference with YOLOv8, selectively filtering high-priority COCO classes (`person` and `cell phone`), and triggering alerts through physical actuators managed by an Arduino Uno/Nano microcontroller.

```
+------------------+     BGR Frame      +------------------+
|  USB Camera /    | -----------------> |  OpenCV Capture  |
|  Stream RTSP     |                    | (cv2.VideoCapture|
+------------------+                    +------------------+
                                                 |
                                                 v
+------------------+   Filtered Bounding+------------------+
|  Alarm Manager / | <----------------- |   YOLOv8 Engine  |
|  Debounce        |     Boxes & Conf   | (Ultralytics)    |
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
                                        | Blinking LED     |
                                        | + Buzzer Siren   |
                                        +------------------+
```

---

## 📁 Project Structure

```
yolo-security-system/
├── main.py                # Orchestrator of the capture, inference and alarm loop
├── detector.py            # Encapsulation of YOLOv8 inference and class filtering
├── serial_controller.py   # Robust Serial controller with State-Tracker and Mock Fallback
├── config.py              # Centralized parameters (PEP8 Dataclasses)
├── utils.py               # Graphics renderer (Overlay GUI) and logging
├── requirements.txt       # Python library dependencies
├── models/                # YOLOv8 weights storage (.pt)
│   └── yolov8n.pt
├── arduino/               # Source code for the Arduino board
│   └── sentinel.ino
├── logs/                  # Audit log history (.log)
├── screenshots/           # Screenshots of intrusion events (.jpg)
└── README.md              # Complete documentation
```

---

## 🔌 Serial Communication Specification

To avoid Buffer Overflow and UART overload on the Arduino's serial port, the **Event-Driven State Transition** pattern was used.

### Protocol:
- **`A1\n`**: Activates the Alarm. Sent **only once** on the `SEGURO -> ALARME` transition.
- **`A0\n`**: Deactivates the Alarm. Sent **only once** on the `ALARME -> SEGURO` transition.
- **`ACK`**: Acknowledgment returned by the Arduino on the Serial monitor.

---

## ⚙️ System Requirements

- **OS**: Ubuntu Linux 20.04 / 22.04 LTS (or later)
- **Python**: 3.9 - 3.11
- **Recommended Hardware**:
  - Intel i5/i7 or AMD Ryzen processor (or NVIDIA Jetson / Raspberry Pi 4/5)
  - USB Webcam or RTSP IP Camera
  - Arduino Uno or Nano
  - Red LED, 220Ω Resistor, 5V Active/Passive Buzzer, Breadboard and Jumper Wires.

---

## 🚀 Installation and Setup (Ubuntu Linux)

### 1. Clone the repository and create a virtual environment
```bash
cd /media/alvaro/HD1/yolo-security-system
python3 -m venv venv
source venv/bin/venv/activate
```

### 2. Install Python dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Serial port permissions on Linux
On Ubuntu Linux, the user must belong to the `dialout` group to access the `/dev/ttyACM0` or `/dev/ttyUSB0` port:
```bash
sudo usermod -a -G dialout $USER
```
*(After running the command, log out and log back in).*

---

## 🎛 Arduino Firmware (Hardware)

### Circuit Assembly:
- **Red LED**: Anode (+) on Arduino **Pin 13** (with a 220Ω resistor in series), Cathode (-) on **GND**.
- **Buzzer**: Positive terminal (+) on Arduino **Pin 9** (PWM), negative terminal (-) on **GND**.

### Uploading the Code:
1. Open the Arduino IDE (`arduino` or `arduino-cli`).
2. Open the `arduino/sentinel.ino` file.
3. Select the **Arduino Uno** (or Nano) board and the `/dev/ttyACM0` port.
4. Upload.

---

## 🏃 How to Run

With the virtual environment activated and the camera connected:

```bash
python main.py
```

*Note: If the Arduino is not connected, the system will detect that the serial port is unavailable and automatically switch to **MOCK MODE** (Serial Simulation), allowing tests without physical hardware.*

To exit the application, press the **`q`** or **`ESC`** key in the video window, or send a `Ctrl+C` signal in the terminal.

---

## 📡 Future Optimization and Scalability

The Sentinel Robot was designed with architectural decoupling (Separation of Concerns):
- **MQTT / IoT Broker**: Easy integration in `main.py` to publish alarm messages to Home Assistant or AWS IoT Core.
- **Telegram / WhatsApp Notification**: Automatic sending of the image saved in `screenshots/` via a Telegram Bot when an `A1` event is recorded.
- **Edge Processing with TensorRT / OpenVINO**: Export of the YOLOv8 model (`yolov8n.onnx` or `yolov8n.engine`) to run at 60+ FPS on embedded devices such as NVIDIA Jetson Nano/Orin.
