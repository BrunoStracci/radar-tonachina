#!/usr/bin/env python3
"""
Debug - Verificar estrutura do Mercado Livre
"""
import asyncio
from playwright.async_api import async_playwright

BASE_URL = "https://www.mercadolivre.com.br"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
        
        print("Acessando Mercado Livre...")
        await page.goto(BASE_URL, wait_until="networkidle")
        await page.wait_for_timeout(3000)
        
        # Salvar screenshot
        await page.screenshot(path='dados/debug/ml_homepage.png')
        print("✅ Screenshot salvo: dados/debug/ml_homepage.png")
        
        # Salvar HTML
        html = await page.content()
        with open('dados/debug/ml_homepage.html', 'w', encoding='utf-8') as f:
            f.write(html)
        print("✅ HTML salvo: dados/debug/ml_homepage.html")
        
        # Procurar por links de categorias
        print("\n🔍 Procurando links de categorias...")
        
        # Tentar vários seletores
        testes = [
            'a[href*="/c/"]',
            'a[href*="category"]',
            '.categories',
            '[data-testid]',
            'nav a',
            '.nav-header-menu a',
            '#nav-header-menu a',
        ]
        
        for seletor in testes:
            try:
                elementos = await page.query_selector_all(seletor)
                print(f"\n{seletor}: {len(elementos)} elementos")
                
                for i, elem in enumerate(elementos[:5]):
                    try:
                        text = await elem.inner_text()
                        href = await elem.get_attribute('href')
                        print(f"  [{i}] {text[:40]} -> {href[:60] if href else 'N/A'}")
                    except:
                        pass
            except Exception as e:
                print(f"{seletor}: ERRO - {e}")
        
        # Tentar acessar página de categorias diretamente
        print("\n\n🌐 Acessando /categorias...")
        await page.goto(f"{BASE_URL}/categorias", wait_until="networkidle")
        await page.wait_for_timeout(3000)
        
        await page.screenshot(path='dados/debug/ml_categorias.png')
        print("✅ Screenshot salvo: dados/debug/ml_categorias.png")
        
        # Procurar categorias nesta página
        print("\n🔍 Procurando na página de categorias...")
        
        seletores_cat = [
            'a[href*="/c/"]',
            '.category',
            '.categories__item',
            '[class*="category"] a',
            'h2 a',
            'h3 a',
        ]
        
        for seletor in seletores_cat:
            try:
                elementos = await page.query_selector_all(seletor)
                if len(elementos) > 0:
                    print(f"\n{seletor}: {len(elementos)} elementos")
                    for i, elem in enumerate(elementos[:10]):
                        try:
                            text = await elem.inner_text()
                            href = await elem.get_attribute('href')
                            if text.strip():
                                print(f"  [{i}] {text.strip()[:50]} -> {href[:70] if href else 'N/A'}")
                        except:
                            pass
            except:
                pass
        
        await browser.close()
        print("\n✅ Debug concluído!")

if __name__ == "__main__":
    asyncio.run(main())
