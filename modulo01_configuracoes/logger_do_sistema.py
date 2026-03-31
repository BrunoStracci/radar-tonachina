import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
try:
    from rich.logging import RichHandler
    from rich.console import Console
except ImportError:  # pragma: no cover
    RichHandler = None  # type: ignore[assignment]
    Console = None  # type: ignore[assignment]

console = Console() if Console is not None else None

def configurar_logger():
    """Configura o log visual e a rotação automática de 7 dias usando pathlib."""
    # Define o diretório de forma robusta e cria se não existir
    pasta_logs = Path("logs_do_robo")
    pasta_logs.mkdir(exist_ok=True)
    
    arquivo_log = pasta_logs / "registro_diario.log"
    
    # Handler para rotação automática (Mantém últimos 7 dias, rotaciona à meia-noite)
    file_handler = TimedRotatingFileHandler(
        filename=arquivo_log,
        when="midnight",
        interval=1,
        backupCount=7,
        encoding="utf-8"
    )
    # Define o formato do texto salvo no arquivo
    file_handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    
    # Configuração base
    handlers = [file_handler]
    if RichHandler is not None and console is not None:
        handlers.append(RichHandler(rich_tracebacks=True, console=console)) # Erros coloridos
    else:
        handlers.append(logging.StreamHandler())

    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
        datefmt="[%X]",
        handlers=handlers
    )
    return logging.getLogger("RoboTonachina")

log = configurar_logger()
