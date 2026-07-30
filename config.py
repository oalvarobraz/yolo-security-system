from dataclasses import dataclass, field
from typing import List, Tuple
import os

@dataclass
class SerialConfig:
    """Configurações da comunicação Serial com o Arduino."""
    port: str = "/dev/ttyUSB0"  # Porta padrão no Ubuntu Linux (ou /dev/ttyACM0)
    baudrate: int = 9600
    timeout: float = 1.0
    enabled: bool = True
    auto_reconnect: bool = True
    reconnect_interval: float = 3.0
    
    # Comandos do protocolo
    CMD_ALARM_ON: str = "A1\n"
    CMD_ALARM_OFF: str = "A0\n"


@dataclass
class DetectorConfig:
    """Configurações do modelo YOLO e filtro de inferência."""
    model_path: str = "models/yolov8n.pt"
    confidence_threshold: float = 0.35
    iou_threshold: float = 0.45
    device: str = "cpu"  # 'cpu', 'cuda:0', ou '0' para GPU NVIDIA
    
    # Classes de interesse conforme mapeamento COCO Dataset
    # 0: person, 67: cell phone
    target_classes: List[str] = field(default_factory=lambda: ["person", "cell phone"])
    
    # Mapeamento de IDs da COCO (person: 0, cell phone: 67)
    target_class_ids: List[int] = field(default_factory=lambda: [0, 67])


@dataclass
class CameraConfig:
    """Configurações de captura de vídeo."""
    source: int = 0  # Índice da webcam (0 para /dev/video0)
    width: int = 640
    height: int = 480
    fps: int = 30
    buffer_size: int = 1  # Minimiza latência de frames na fila da OpenCV


@dataclass
class AlarmConfig:
    """Configurações de lógica de alarme e persistência."""
    # Número de frames consecutivos sem detecção para desligar o alarme (Histerese/Debounce)
    off_delay_frames: int = 15
    save_screenshots: bool = True
    screenshot_dir: str = "screenshots"


@dataclass
class AppConfig:
    """Configuração geral da aplicação."""
    project_name: str = "Robô Sentinela Inteligente"
    log_dir: str = "logs"
    log_level: str = "INFO"
    serial: SerialConfig = field(default_factory=SerialConfig)
    detector: DetectorConfig = field(default_factory=DetectorConfig)
    camera: CameraConfig = field(default_factory=CameraConfig)
    alarm: AlarmConfig = field(default_factory=AlarmConfig)

    def __post_init__(self):
        """Garante a criação de diretórios essenciais."""
        os.makedirs(self.log_dir, exist_ok=True)
        os.makedirs(self.alarm.screenshot_dir, exist_ok=True)
        os.makedirs(os.path.dirname(self.detector.model_path), exist_ok=True)
