#!/usr/bin/env python3
"""
Teste de login no Emilar - Compara preços logado vs deslogado
"""
import asyncio
from playwright.async_api import async_playwright

BASE_URL = "https://www.emilar.com.br"
EMAIL = "tonachina.marketplaces@gmail.com"
SENHA = "Restrito#66"

async def testar_login():
    print("=" * 60)
    print("TESTE DE LOGIN EMILAR")
    print("=" * 60)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # Visible para debug
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()
        
        # Teste 1: Acessa página de categoria SEM login
        print("\n[TESTE 1] Acessando categoria SEM login...")
        await page.goto(f"{BASE_URL}/1-1-EMILAR-IMPORT", wait_until="networkidle")
        await page.wait_for_timeout(3000)
        
        # Tenta encontrar preços
        precos_sem_login = await page.query_selector_all('.itembox-price')
        print(f"  Preços encontrados: {len(precos_sem_login)}")
        
        if precos_sem_login:
            primeiro_preco = await precos_sem_login[0].inner_text()
            print(f"  1º preço: {primeiro_preco.strip()}")
        
        # Tira screenshot
        await page.screenshot(path="dados/debug/emilar_sem_login.png")
        print("  Screenshot salvo: emilar_sem_login.png")
        
        # Teste 2: Realiza login
        print("\n[TESTE 2] Realizando login...")
        await page.goto(f"{BASE_URL}/index.php?route=account/login", wait_until="domcontentloaded")
        
        # Aguarda formulário carregar
        print("  Aguardando formulário...")
        await page.wait_for_selector('input[name="email_login"]', timeout=10000)
        await page.wait_for_timeout(2000)
        
        # Preenche campos
        await page.fill('input[name="email_login"]', EMAIL)
        await page.fill('input[name="password"]', SENHA)
        print("  ✓ Credenciais preenchidas")
        
        # Clica em login - tenta múltiplos seletores
        try:
            await page.click('input[type="submit"]', timeout=5000)
        except:
            try:
                await page.click('button[type="submit"]', timeout=5000)
            except:
                await page.click('#button-login', timeout=5000)
        
        print("  ✓ Botão clicado")
        await page.wait_for_timeout(5000)
        
        # Verifica se logou
        url_atual = page.url
        print(f"  URL após login: {url_atual}")
        
        if "account/login" in url_atual:
            print("  ❌ Login falhou - ainda na página de login")
            erro = await page.query_selector('.alert-danger')
            if erro:
                msg = await erro.inner_text()
                print(f"  Erro: {msg}")
        else:
            print("  ✅ Login realizado!")
            
            # Verifica nome do usuário
            conta_link = await page.query_selector('a[href*="account/account"]')
            if conta_link:
                texto = await conta_link.inner_text()
                print(f"  Usuário: {texto}")
        
        # Teste 3: Acessa categoria COM login
        print("\n[TESTE 3] Acessando categoria COM login...")
        await page.goto(f"{BASE_URL}/1-1-EMILAR-IMPORT", wait_until="networkidle")
        await page.wait_for_timeout(3000)
        
        precos_com_login = await page.query_selector_all('.itembox-price')
        print(f"  Preços encontrados: {len(precos_com_login)}")
        
        if precos_com_login:
            primeiro_preco = await precos_com_login[0].inner_text()
            print(f"  1º preço: {primeiro_preco.strip()}")
        
        # Tira screenshot
        await page.screenshot(path="dados/debug/emilar_com_login.png")
        print("  Screenshot salvo: emilar_com_login.png")
        
        await browser.close()
        
        print("\n" + "=" * 60)
        print("TESTE CONCLUÍDO")
        print("=" * 60)

if __name__ == "__main__":
    asyncio.run(testar_login())
