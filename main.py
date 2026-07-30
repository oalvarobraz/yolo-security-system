import sys
import time
import signal
import cv2
import logging
from typing import Optional

from config import AppConfig
from utils import setup_logger, draw_detection_overlay, save_alarm_screenshot
from detector import ObjectDetector
from serial_controller import SerialController


class SentinelRobotApp:
    
    def __init__(self):
        self.config = AppConfig()
        self.input_buffer = ""
        self.logger = setup_logger(self.config.log_dir, self.config.log_level)
        
        self.logger.info("=" * 60)
        self.logger.info(f"Iniciando {self.config.project_name}")
        self.logger.info("=" * 60)

        # Componentes do sistema
        self.detector = ObjectDetector(self.config.detector, self.logger)
        self.serial = SerialController(
            port=self.config.serial.port,
            baudrate=self.config.serial.baudrate,
            timeout=self.config.serial.timeout,
            logger=self.logger
        )
        
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running: bool = False
        
        # Gerenciamento de Estado do Alarme com Debounce / Histerese
        self.alarm_active: bool = False
        self.absence_counter: int = 0
        self.last_alarm_screenshot_time: float = 0.0

        # Tratamento de Sinais de Interrupção (Ctrl+C no Linux)
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, sig, frame):
        """Trata interrupções externas para encerramento gracioso."""
        self.logger.info("Sinal de interrupção recebido (SIGINT/SIGTERM). Encerrando...")
        self.stop()

    def init_camera(self) -> bool:
        """
        Inicializa a captura de vídeo OpenCV com suporte a reconexão.
        
        :return: True se a câmera for aberta com sucesso, False caso contrário.
        """
        self.logger.info(f"Abrindo câmera no índice {self.config.camera.source}...")
        self.cap = cv2.VideoCapture(self.config.camera.source)
        
        if not self.cap.isOpened():
            self.logger.error(f"[ERRO DE CÂMERA] Não foi possível abrir o dispositivo de vídeo index={self.config.camera.source}.")
            return False
            
        # Otimiza o buffer e resolução da câmera para latência mínima
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.camera.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.camera.height)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, self.config.camera.buffer_size)
        
        actual_w = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        actual_h = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        self.logger.info(f"Câmera inicializada: Resolução {int(actual_w)}x{int(actual_h)}.")
        return True

    def run(self):
        """
        Loop principal de monitoramento em tempo real.
        """
        if not self.init_camera():
            self.logger.error("Falha ao inicializar dispositivo de captura. Encerrando aplicação.")
            self.cleanup()
            return

        self.is_running = True
        self.logger.info("Iniciando loop de monitoramento de vídeo em tempo real. Pressione 'q' para sair.")

        prev_time = time.time()
        fps = 0.0

        while self.is_running:
            ret, frame = self.cap.read()
            
            # Tratamento de frame nulo ou desconexão da câmera
            if not ret or frame is None:
                self.logger.warning("[AVISO CÂMERA] Frame não capturado ou corrompido. Aguardando reconexão...")
                time.sleep(0.5)
                # Tenta reabrir a câmera se for desconectada
                if not self.cap.isOpened():
                    self.init_camera()
                continue

            # Inferência YOLOv8
            detections, has_target, inference_time_ms = self.detector.detect(frame)

            # Lógica de Alarme com Histerese (Debounce Temporal)
            if has_target:
                self.absence_counter = 0
                if not self.alarm_active:
                    self.alarm_active = True
                    self.serial.set_alarm_state(True)
                    
                    # Salva screenshot se ativado e respeitando intervalo mínimo
                    now = time.time()
                    if self.config.alarm.save_screenshots and (now - self.last_alarm_screenshot_time > 5.0):
                        target_names = [d["class_name"] for d in detections if d["is_target"]]
                        main_target = target_names[0] if target_names else "target"
                        imgPath = save_alarm_screenshot(frame, self.config.alarm.screenshot_dir, main_target)
                        self.logger.info(f"Captura de tela salva: {imgPath}")
                        self.last_alarm_screenshot_time = now
            else:
                self.absence_counter += 1
                # Desliga o alarme apenas após 'off_delay_frames' sem nenhuma detecção alvo
                if self.alarm_active and self.absence_counter >= self.config.alarm.off_delay_frames:
                    self.alarm_active = False
                    self.serial.set_alarm_state(False)
                    self.logger.info(f"Objeto ausente por {self.absence_counter} frames. Alarme desativado.")

            # Cálculo de FPS
            current_time = time.time()
            time_diff = current_time - prev_time
            if time_diff > 0:
                fps = 1.0 / time_diff
            prev_time = current_time

            # Renderização da Interface Gráfica
            display_frame = draw_detection_overlay(frame, detections, self.alarm_active, fps, self.input_buffer)
            cv2.imshow("Robo Sentinela Inteligente - YOLOv8 + Arduino", display_frame)

            key = cv2.waitKey(1) & 0xFF                                                            
                                                                                           
            if key != 255:  # 255 significa que nenhuma tecla foi pressionada no frame             
                if key in (13, 10):  # Tecla ENTER pressionada!                                    
                    command = self.input_buffer.strip().upper()                                    
                    self.logger.info(f"[COMANDO DIGITADO]: '{command}'")                           
                                                                                                
                    # Avalia o comando completo de múltiplos caracteres                            
                    if command == "A1":                                                            
                        self.alarm_active = True                                                   
                        self.serial.set_alarm_state(True)                                          
                        self.logger.info("[COMANDO] Alarme ATIVADO via comando A1!")               
            
                    elif command == "A0":
                        self.alarm_active = False
                        self.serial.set_alarm_state(False)
                        self.logger.info("[COMANDO] Alarme DESATIVADO via comando A0!")            
                        
                    elif command == "SAIR":
                        self.stop()
                        
                    # Limpa o buffer para o próximo comando
                    self.input_buffer = ""
        
                elif key in (8, 127):  # Tecla BACKSPACE (apagar)
                    self.input_buffer = self.input_buffer[:-1]
        
                elif 32 <= key <= 126:  # Apenas caracteres imprimíveis (letras, números)          
                    self.input_buffer += chr(key)


        self.cleanup()

    def stop(self):
        """Para a execução do loop principal."""
        self.is_running = False

    def cleanup(self):
        """Garante a liberação de recursos de hardware."""
        self.logger.info("Executando procedimentos de rotina de limpeza de recursos...")
        if self.cap and self.cap.isOpened():
            self.cap.release()
            self.logger.info("Câmera liberada.")
        
        if self.serial:
            self.serial.close()
            
        cv2.destroyAllWindows()
        self.logger.info("Aplicação finalizada com sucesso.")


if __name__ == "__main__":
    app = SentinelRobotApp()
    app.run()
