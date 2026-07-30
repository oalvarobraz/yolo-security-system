import time
import logging
from typing import List, Dict, Any, Tuple, Optional
import numpy as np
from ultralytics import YOLO
from config import DetectorConfig

class ObjectDetector:
    def __init__(self, config: DetectorConfig, logger: Optional[logging.Logger] = None):
        self.config = config
        self.logger = logger or logging.getLogger("SentinelRobot")
        self.model: Optional[YOLO] = None
        self.load_model()

    def load_model(self) -> bool:
        """
        Carrega o modelo YOLOv8 a partir do arquivo .pt.
        
        Se o modelo não existir localmente, a Ultralytics fará o download automático.
        
        :return: True se carregado com sucesso, False em caso de erro fatal.
        """
        try:
            self.logger.info(f"Carregando modelo YOLOv8 ({self.config.model_path}) no dispositivo {self.config.device}...")
            start_time = time.time()
            
            self.model = YOLO(self.config.model_path)
            
            elapsed = (time.time() - start_time) * 1000
            self.logger.info(f"Modelo YOLOv8 carregado com sucesso em {elapsed:.2f}ms.")
            return True
            
        except Exception as e:
            self.logger.error(f"[ERRO CRÍTICO] Falha ao carregar o modelo YOLOv8: {e}")
            self.model = None
            return False

    def detect(self, frame: np.ndarray) -> Tuple[List[Dict[str, Any]], bool, float]:
        """
        Executa inferência em um frame de vídeo BGR.
        
        :param frame: Imagem BGR (numpy array OpenCV).
        :return: Tupla (lista_de_detecções, flag_tem_alvo, tempo_inferencia_ms).
                 lista_de_detecções contem dicts:
                 {'box': [x1,y1,x2,y2], 'class_name': str, 'class_id': int, 'confidence': float, 'is_target': bool}
        """
        if self.model is None:
            self.logger.error("Detector executado sem modelo carregado.")
            return [], False, 0.0

        start_time = time.time()
        
        # Executa inferência com os parâmetros configurados de IoU e Confiança
        results = self.model.predict(
            source=frame,
            conf=self.config.confidence_threshold,
            iou=self.config.iou_threshold,
            device=self.config.device,
            verbose=False
        )
        
        inference_time_ms = (time.time() - start_time) * 1000
        
        detections: List[Dict[str, Any]] = []
        has_target_detected = False
        
        if len(results) > 0 and results[0].boxes is not None:
            boxes = results[0].boxes
            
            for box in boxes:
                # Coordenadas inteiras da bounding box
                x1, y1, x2, y2 = map(int, box.xyxy[0].cpu().numpy())
                conf = float(box.conf[0].cpu().numpy())
                cls_id = int(box.cls[0].cpu().numpy())
                class_name = self.model.names.get(cls_id, f"class_{cls_id}")
                
                # Verifica se a classe detectada é uma das classes alvo (person ou cell phone)
                is_target = (cls_id in self.config.target_class_ids) or (class_name.lower() in self.config.target_classes)
                
                if is_target:
                    has_target_detected = True
                
                detections.append({
                    "box": [x1, y1, x2, y2],
                    "class_name": class_name,
                    "class_id": cls_id,
                    "confidence": conf,
                    "is_target": is_target
                })

                print(f"[DEBUG YOLO] Detectado: {class_name} | Confiança: {conf:.2f}")

        return detections, has_target_detected, inference_time_ms
