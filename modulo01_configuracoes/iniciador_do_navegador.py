import asyncio
from pathlib import Path
from playwright.async_api import async_playwright
from modulo01_configuracoes.logger_do_sistema import log

async def iniciar_navegador_com_avantpro(caminho_perfil: str, caminho_extensao: str):
    """
    Inicia o Chromium de forma assíncrona blindando os caminhos com pathlib.
    Isso evita que o robô quebre se mudarmos a pasta de servidor ou disco rígido.
    """
    extensao_path = Path(caminho_extensao)
    perfil_path = Path(caminho_perfil)
    
    if not extensao_path.exists():
        log.error(f"Extensão não encontrada no caminho absoluto: {extensao_path.resolve()}")
        raise FileNotFoundError(f"Extensão não encontrada em: {extensao_path.resolve()}")

    log.info("Iniciando motor de renderização assíncrono (Playwright)...")
    
    playwright = await async_playwright().start()
    
    # Resolve os caminhos para o padrão absoluto do Sistema Operacional
    ext_str = str(extensao_path.resolve())
    
    argumentos_chrome = [
        f"--disable-extensions-except={ext_str}",
        f"--load-extension={ext_str}",
        "--disable-blink-features=AutomationControlled"
    ]
    
    log.info("Lançando contexto persistente Chromium com AvantPro...")
    contexto = await playwright.chromium.launch_persistent_context(
        user_data_dir=str(perfil_path.resolve()),
        headless=False,
        args=argumentos_chrome,
        viewport={"width": 1366, "height": 768}
    )
    
    log.info("Navegador assíncrono iniciado com sucesso! [green]✔[/green]", extra={"markup": True})
    return playwright, contexto
