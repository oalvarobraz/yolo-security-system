import cv2
import logging
import os
import time
from typing import List, Dict, Any, Tuple
from datetime import datetime

def setup_logger(log_dir: str = "logs", log_level: str = "INFO") -> logging.Logger:
    """
    Configura e retorna o sistema de logs centralizado da aplicação.
    
    Salva os logs em arquivo com rotação temporal básica e exibe no console.
    
    :param log_dir: Diretório para armazenar arquivos de log.
    :param log_level: Nível de verbosidade ('DEBUG', 'INFO', 'WARNING', 'ERROR').
    :return: Instância de Logger do módulo logging.
    """
    os.makedirs(log_dir, exist_ok=True)
    log_filename = datetime.now().strftime("sentinel_%Y%m%d_%H%M%S.log")
    log_filepath = os.path.join(log_dir, log_filename)
    
    logger = logging.getLogger("SentinelRobot")
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    
    # Evita duplicar handlers caso a função seja chamada mais de uma vez
    if logger.hasHandlers():
        logger.handlers.clear()
        
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(filename)s:%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Handler de Console
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Handler de Arquivo
    file_handler = logging.FileHandler(log_filepath, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    logger.info(f"Logger inicializado com sucesso. Arquivo de log: {log_filepath}")
    return logger


def draw_detection_overlay(
    frame: cv2.Mat,
    detections: List[Dict[str, Any]],
    alarm_active: bool,
    fps: float,
    input_buffer: str = ""
) -> cv2.Mat:
    """
    Desenha caixas delimitadoras (bounding boxes), rótulos, indicador de FPS,
    banner de status do alarme e buffer de comando no frame de vídeo.
    """
    annotated_frame = frame.copy()
    height, width, _ = annotated_frame.shape
    
    # Desenhar detecções
    for det in detections:
        x1, y1, x2, y2 = det["box"]
        class_name = det["class_name"]
        conf = det["confidence"]
        is_target = det["is_target"]
        
        # Cor da caixa: Vermelho para alvo de alarme, Verde para objeto irrelevante
        color = (0, 0, 255) if is_target else (0, 255, 0)
        thickness = 3 if is_target else 1
        
        # Bounding box
        cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, thickness)
        
        # Label com fundo colorido
        label = f"{class_name.upper()} {conf:.2f}"
        (text_width, text_height), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
        )
        
        cv2.rectangle(
            annotated_frame,
            (x1, y1 - text_height - 6),
            (x1 + text_width + 4, y1),
            color,
            -1
        )
        cv2.putText(
            annotated_frame,
            label,
            (x1 + 2, y1 - 4),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1,
            cv2.LINE_AA
        )

    # Desenhar Banner de Status Superior
    banner_height = 40
    banner_color = (0, 0, 180) if alarm_active else (40, 40, 40)
    cv2.rectangle(annotated_frame, (0, 0), (width, banner_height), banner_color, -1)
    
    status_text = "STATUS: ALARME ATIVADO! DETECCAO ALVO!" if alarm_active else "STATUS: MONITORANDO (SISTEMA SEGURO)"
    cv2.putText(
        annotated_frame,
        status_text,
        (15, 26),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2,
        cv2.LINE_AA
    )
    
    # Desenhar contador de FPS
    fps_text = f"FPS: {fps:.1f}"
    cv2.putText(
        annotated_frame,
        fps_text,
        (width - 120, 26),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (0, 255, 255),
        2,
        cv2.LINE_AA
    )

    # Desenhar o texto do comando digitado pelo usuário (se houver)
    if input_buffer:
        cv2.putText(
            annotated_frame,
            f"Comando Digitado: {input_buffer}_",
            (20, height - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 0),
            2,
            cv2.LINE_AA
        )
    
    return annotated_frame


def save_alarm_screenshot(frame: cv2.Mat, screenshot_dir: str, class_name: str) -> str:
    """
    Salva uma captura do frame quando um evento de alarme é disparado.
    
    :param frame: Frame a ser salvo.
    :param screenshot_dir: Diretório de destino.
    :param class_name: Classe que motivou o disparo.
    :return: Caminho do arquivo salvo.
    """
    os.makedirs(screenshot_dir, exist_ok=True)
    filename = datetime.now().strftime(f"alarm_{class_name}_%Y%m%d_%H%M%S.jpg")
    filepath = os.path.join(screenshot_dir, filename)
    cv2.imwrite(filepath, frame)
    return filepath
