"""Debug interativo - abre navegador visível para mapear seletores."""
import asyncio
import sys
sys.path.insert(0, '.')

from playwright.async_api import async_playwright
from modulo01_configuracoes import Senhas, log

# URL de um produto para teste
URL_TESTE = "https://clinkimport.com/produto/abridor-garrafa-aco-inox-acrilico-8-5-cm-x-4-5-cm-ck4527-536"

async def debug_interativo():
    """Abre navegador visível e permite inspecionar elementos."""
    print("=" * 60)
    print("DEBUG INTERATIVO - MAPEAMENTO DE SELETORES")
    print("=" * 60)
    print(f"\nUsuario: {Senhas.CLINK_USER}")
    print(f"Produto de teste: {URL_TESTE}")
    print("\nO navegador vai abrir em modo VISIVEL.")
    print("Faca login manualmente e navegue ate o produto.")
    print("Depois me diga quais sao as classes dos elementos:")
    print("  - Preco avulso")
    print("  - Preco da caixa")
    print("  - Quantidade na caixa master")
    print("  - Material/dimensoes")
    print("  - URL da imagem principal")
    print("\nPressione ENTER no terminal quando estiver pronto...")
    
    input()  # Aguarda usuario pressionar ENTER
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        
        # Abre pagina de login
        await page.goto("https://clinkimport.com/cliente/entrar")
        print("\n[1] Pagina de login aberta.")
        print("[2] Faca login MANUALMENTE no navegador.")
        print("[3] Depois navegue ate um produto.")
        print("[4] Pressione ENTER aqui quando estiver no produto...")
        
        input()  # Aguarda usuario fazer login e navegar
        
        print(f"\n[5] URL atual: {page.url}")
        print("\n[6] Agora me passa os seletores que voce encontrou:")
        print("    (inspecione com F12 > clicar no elemento > copiar selector)")
        
        # Mantem navegador aberto
        print("\n[NAVEGADOR ABERTO] Pressione ENTER para fechar...")
        input()
        
        await browser.close()
        print("\nDebug finalizado.")

if __name__ == "__main__":
    asyncio.run(debug_interativo())
