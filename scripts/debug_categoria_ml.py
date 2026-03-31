#!/usr/bin/env python3
"""
Debug - Verificar estrutura real de uma categoria ML
"""
import asyncio
from playwright.async_api import async_playwright

BASE_URL = "https://www.mercadolivre.com.br"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        page = await context.new_page()
        
        # Acessar categoria específica
        cat_id = "MLB1574"  # Casa, Móveis e Decoração
        print(f"Acessando categoria {cat_id}...")
        
        await page.goto(f"{BASE_URL}/c/{cat_id}", wait_until="networkidle")
        await page.wait_for_timeout(3000)
        
        # Salvar screenshot
        await page.screenshot(path='dados/debug/ml_categoria_teste.png')
        print("✅ Screenshot salvo")
        
        # Procurar por diferentes elementos
        print("\nProcurando elementos na página...")
        
        # Testar vários seletores
        testes = [
            'h1', 'h2', 'h3',
            '[class*="category"]', '[class*="filter"]', '[class*="breadcrumb"]',
            'a[href*="/c/"]', '[data-testid]',
            '.ui-search', '.andes-list', '.andes-card',
        ]
        
        for seletor in testes:
            try:
                elems = await page.query_selector_all(seletor)
                if len(elems) > 0:
                    print(f"\n{seletor}: {len(elems)} elementos")
                    for i, elem in enumerate(elems[:5]):
                        try:
                            text = await elem.inner_text()
                            href = await elem.get_attribute('href')
                            print(f"  [{i}] {text[:60].strip()} | href: {href[:50] if href else 'N/A'}")
                        except:
                            pass
            except Exception as e:
                pass
        
        # Pegar HTML para análise manual
        html = await page.content()
        with open('dados/debug/ml_categoria_teste.html', 'w', encoding='utf-8') as f:
            f.write(html)
        print("\n✅ HTML salvo em dados/debug/ml_categoria_teste.html")
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
