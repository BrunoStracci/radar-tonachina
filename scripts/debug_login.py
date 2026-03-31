"""Script de debug do login Clink - modo visível."""
import asyncio
import sys
sys.path.insert(0, '.')

from playwright.async_api import async_playwright
from modulo01_configuracoes import Senhas, log

async def debug_login():
    """Executa login em modo visível para debug."""
    print("=== DEBUG DO LOGIN CLINK ===")
    print(f"Usuário: {Senhas.CLINK_USER}")
    
    async with async_playwright() as p:
        # Abre em modo VISÍVEL (headed) para ver o que acontece
        browser = await p.chromium.launch(headless=False, slow_mo=100)
        context = await browser.new_context()
        page = await context.new_page()
        
        print("\n1. Abrindo página de login...")
        await page.goto("https://clinkimport.com/cliente/entrar", wait_until="networkidle")
        
        print("2. Aguardando 3 segundos para você ver a página...")
        await asyncio.sleep(3)
        
        print("3. Tentando localizar campos...")
        
        # Tenta encontrar o campo de email
        email_field = await page.query_selector('input[type="email"]')
        if email_field:
            print("   [OK] Campo de email encontrado")
            await email_field.fill(Senhas.CLINK_USER or "")
            print("   [OK] Email preenchido")
        else:
            print("   [ERRO] Campo de email NAO encontrado")
        
        # Tenta encontrar o campo de senha
        senha_field = await page.query_selector('input[type="password"]')
        if senha_field:
            print("   [OK] Campo de senha encontrado")
            await senha_field.fill(Senhas.CLINK_PASS or "")
            print("   [OK] Senha preenchida")
        else:
            print("   [ERRO] Campo de senha NAO encontrado")
        
        print("\n4. Procurando botão de submit...")
        
        # Lista de possíveis botões
        botoes = [
            'button[type="submit"]',
            'input[type="submit"]',
            'button:has-text("Entrar")',
            'button:has-text("Login")',
            'button:has-text("Acessar")',
            'button',
            'input[type="button"]',
        ]
        
        for selector in botoes:
            elemento = await page.query_selector(selector)
            if elemento:
                texto = await elemento.text_content() or ""
                print(f"   Botao encontrado: '{selector}' -> texto: '{texto.strip()}'")
                
                # Tenta clicar no primeiro botão que faz sentido
                if "entrar" in texto.lower() or selector == 'button[type="submit"]':
                    print(f"   >>> Clicando neste botao...")
                    await elemento.click()
                    break
        
        print("\n5. Aguardando 5 segundos após submit...")
        await asyncio.sleep(5)
        
        print(f"\n6. URL atual: {page.url}")
        
        if "cliente/entrar" in page.url:
            print("   [ERRO] Ainda na pagina de login (falha)")
            
            print("\n7. Tirando screenshot do erro...")
            await page.screenshot(path="debug_login_erro.png")
            print("   Screenshot salvo: debug_login_erro.png")
        else:
            print("   [OK] Login parece ter funcionado!")
            print(f"   Nova URL: {page.url}")
        
        print("\n8. Aguardando 5 segundos antes de fechar...")
        await asyncio.sleep(5)
        
        await browser.close()
        print("\n=== DEBUG FINALIZADO ===")

if __name__ == "__main__":
    asyncio.run(debug_login())
