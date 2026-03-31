"""
Sistema de Logging Estruturado

Funcionalidades:
- Logging em JSON para fácil parsing
- Rotação automática de logs
- Níveis configuráveis
- Contexto de request (request_id)
- Logs separados por módulo
"""

import logging
import logging.handlers
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import traceback
import uuid


class JSONFormatter(logging.Formatter):
    """Formatter que gera logs em JSON"""
    
    def format(self, record: logging.LogRecord) -> str:
        """Formata log record como JSON"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Adiciona contexto extra se disponível
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id
        
        if hasattr(record, "user"):
            log_data["user"] = record.user
        
        if hasattr(record, "duration_ms"):
            log_data["duration_ms"] = record.duration_ms
        
        # Adiciona exception info se disponível
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": traceback.format_exception(*record.exc_info)
            }
        
        # Adiciona campos extras customizados
        if hasattr(record, "extra_data"):
            log_data.update(record.extra_data)
        
        return json.dumps(log_data, ensure_ascii=False)


class ContextFilter(logging.Filter):
    """Filtro para adicionar contexto aos logs"""
    
    def __init__(self):
        super().__init__()
        self.request_id = None
        self.user = None
    
    def filter(self, record: logging.LogRecord) -> bool:
        """Adiciona contexto ao record"""
        if self.request_id:
            record.request_id = self.request_id
        if self.user:
            record.user = self.user
        return True


def setup_logger(
    name: str,
    log_file: Optional[Path] = None,
    level: str = "INFO",
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5,
    use_json: bool = True
) -> logging.Logger:
    """
    Configura logger com rotação de arquivos
    
    Args:
        name: Nome do logger
        log_file: Caminho do arquivo de log (None = apenas console)
        level: Nível de log (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        max_bytes: Tamanho máximo do arquivo antes de rotacionar
        backup_count: Número de arquivos de backup
        use_json: Se True, usa formato JSON
    
    Returns:
        Logger configurado
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))
    
    # Remove handlers existentes
    logger.handlers.clear()
    
    # Formatter
    if use_json:
        formatter = JSONFormatter()
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler com rotação
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.handlers.RotatingFileHandler(
            filename=str(log_file),
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Obtém logger configurado
    
    Args:
        name: Nome do módulo (use __name__)
    
    Returns:
        Logger
    """
    return logging.getLogger(name)


class LoggerAdapter(logging.LoggerAdapter):
    """Adapter para adicionar contexto extra aos logs"""
    
    def process(self, msg, kwargs):
        """Adiciona contexto extra"""
        # Adiciona extra_data se não existir
        if 'extra' not in kwargs:
            kwargs['extra'] = {}
        
        # Merge com contexto do adapter
        if hasattr(self, 'extra_data'):
            kwargs['extra'].update(self.extra_data)
        
        return msg, kwargs


def create_request_logger(logger: logging.Logger, request_id: Optional[str] = None) -> LoggerAdapter:
    """
    Cria logger com contexto de request
    
    Args:
        logger: Logger base
        request_id: ID do request (gera novo se None)
    
    Returns:
        LoggerAdapter com contexto
    """
    if request_id is None:
        request_id = str(uuid.uuid4())
    
    adapter = LoggerAdapter(logger, {})
    adapter.extra_data = {"request_id": request_id}
    
    return adapter


# Logger global padrão
default_logger = setup_logger(
    name="consolidacao",
    log_file=Path("logs/consolidacao.log"),
    level="INFO",
    use_json=True
)


# Funções de conveniência
def log_info(message: str, **kwargs):
    """Log info com contexto extra"""
    default_logger.info(message, extra={"extra_data": kwargs})


def log_warning(message: str, **kwargs):
    """Log warning com contexto extra"""
    default_logger.warning(message, extra={"extra_data": kwargs})


def log_error(message: str, exc_info: bool = False, **kwargs):
    """Log error com contexto extra"""
    default_logger.error(message, exc_info=exc_info, extra={"extra_data": kwargs})


def log_debug(message: str, **kwargs):
    """Log debug com contexto extra"""
    default_logger.debug(message, extra={"extra_data": kwargs})


def log_critical(message: str, exc_info: bool = True, **kwargs):
    """Log critical com contexto extra"""
    default_logger.critical(message, exc_info=exc_info, extra={"extra_data": kwargs})


class PerformanceLogger:
    """Context manager para logging de performance"""
    
    def __init__(self, logger: logging.Logger, operation: str, **context):
        """
        Args:
            logger: Logger a usar
            operation: Nome da operação
            context: Contexto adicional
        """
        self.logger = logger
        self.operation = operation
        self.context = context
        self.start_time = None
    
    def __enter__(self):
        """Inicia timer"""
        self.start_time = datetime.now()
        self.logger.info(
            f"Iniciando: {self.operation}",
            extra={"extra_data": self.context}
        )
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Finaliza e loga duração"""
        duration_ms = (datetime.now() - self.start_time).total_seconds() * 1000
        
        if exc_type is None:
            self.logger.info(
                f"Concluído: {self.operation}",
                extra={
                    "extra_data": {
                        **self.context,
                        "duration_ms": round(duration_ms, 2),
                        "status": "success"
                    }
                }
            )
        else:
            self.logger.error(
                f"Erro em: {self.operation}",
                exc_info=(exc_type, exc_val, exc_tb),
                extra={
                    "extra_data": {
                        **self.context,
                        "duration_ms": round(duration_ms, 2),
                        "status": "error"
                    }
                }
            )
        
        return False  # Não suprime exceção


# Exemplo de uso:
# with PerformanceLogger(logger, "consolidar_produtos", fornecedor="emilar"):
#     # código aqui
#     pass
