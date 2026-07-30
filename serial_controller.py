import time
import logging
from typing import Optional
import serial

class SerialController:
    
    def __init__(self, port: str = "/dev/ttyACM0", baudrate: int = 9600, timeout: float = 1.0, logger: Optional[logging.Logger] = None):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.logger = logger or logging.getLogger("SentinelRobot")
        
        self.serial_conn: Optional[serial.Serial] = None
        self.is_connected: bool = False
        self.alarm_state: bool = False  # False = Normal (A0), True = Alarme (A1)
        
        self.connect()

    def connect(self) -> bool:
        """
        Tenta estabelecer conexão serial com o dispositivo na porta configurada.
        
        :return: True se conectado com sucesso, False em caso de falha.
        """
        try:
            self.logger.info(f"Tentando conectar ao Arduino na porta serial {self.port} ({self.baudrate} baud)...")
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout
            )
            # Aguarda tempo de auto-reset do Arduino após abertura da porta serial (DTR reset)
            time.sleep(2.0)
            self.is_connected = True
            self.logger.info(f"Conexão Serial estabelecida com sucesso em {self.port}.")
            
            # Inicializa Arduino em estado desativado (A0)
            self.send_command("A0\n")
            return True
            
        except (serial.SerialException, OSError) as e:
            self.is_connected = False
            self.logger.warning(
                f"[FALHA SERIAL] Não foi possível abrir a porta {self.port}: {e}. "
                "Operando em MODO MOCK (Simulação Serial)."
            )
            return False

    def set_alarm_state(self, trigger_alarm: bool) -> bool:
        """
        Atualiza o estado do alarme. Envia comando serial APENAS se houver mudança de estado.
        
        :param trigger_alarm: True para ativar alarme (A1), False para desativar (A0).
        :return: True se o comando foi processado com sucesso.
        """
        # Se o estado desejado for igual ao estado atual, não envia nada (evita serial flood)
        if trigger_alarm == self.alarm_state:
            return True

        command = "A1\n" if trigger_alarm else "A0\n"
        success = self.send_command(command)
        
        if success:
            self.alarm_state = trigger_alarm
            state_str = "ACTIVATED" if trigger_alarm else "DEACTIVATED"
            self.logger.info(f"[ESTADO ALTERADO] Alarme hardware transmitido via Serial: {state_str} (Comando: {command.strip()})")
        
        return success

    def send_command(self, command: str) -> bool:
        """
        Envia uma string de comando para a porta serial com tratamento de erros.
        
        :param command: String de comando a ser enviada (ex: "A1\n").
        :return: True se enviado com sucesso ou operando em Mock Mode.
        """
        if not self.is_connected or self.serial_conn is None:
            self.logger.debug(f"[MOCK SERIAL] Comando simulado enviado: {command.strip()}")
            return True

        try:
            self.serial_conn.write(command.encode('utf-8'))
            self.serial_conn.flush()
            
            # Leitura opcional de confirmação (ACK) se disponível
            if self.serial_conn.in_waiting > 0:
                response = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
                if response:
                    self.logger.debug(f"[SERIAL ACK] Resposta do Arduino: {response}")
            return True
            
        except serial.SerialException as e:
            self.logger.error(f"[ERRO SERIAL] Falha de comunicação na transmissão do comando '{command.strip()}': {e}")
            self.is_connected = False
            return False

    def read_response(self) -> Optional[str]:
        """Lê linha da porta serial se houver dados pendentes."""
        if not self.is_connected or self.serial_conn is None:
            return None
        try:
            if self.serial_conn.in_waiting > 0:
                return self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
        except serial.SerialException as e:
            self.logger.error(f"[ERRO SERIAL READ]: {e}")
            self.is_connected = False
        return None

    def close(self):
        """Garante o encerramento gracioso e desligamento do alarme no fechamento."""
        if self.is_connected and self.serial_conn is not None:
            try:
                # Garante que o alarme desligue antes de fechar a porta
                self.send_command("A0\n")
                self.serial_conn.close()
                self.logger.info("Porta Serial encerrada com segurança.")
            except Exception as e:
                self.logger.error(f"Erro ao fechar conexão serial: {e}")
        self.is_connected = False
