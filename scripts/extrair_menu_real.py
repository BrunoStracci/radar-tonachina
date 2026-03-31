#!/usr/bin/env python3
"""
Extrair paths reais do menu 1-EMILAR-IMPORT
"""
import asyncio
from playwright.async_api import async_playwright
import re

BASE_URL = 'https://www.emilar.com.br'

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # False para ver
        page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
        
        print('Acessando site...')
        await page.goto(BASE_URL, wait_until='networkidle')
        await page.wait_for_timeout(3000)
        
        print('\n1. Clicando em Departamentos...')
        try:
            await page.click('text=Departamentos', timeout=5000)
            await page.wait_for_timeout(2000)
        except Exception as e:
            print(f'  Não conseguiu clicar: {e}')
        
        print('\n2. Procurando 1-EMILAR-IMPORT...')
        # Tenta passar mouse sobre elementos que contenham "1-EMILAR"
        elementos = await page.query_selector_all('text=/1-EMILAR/i')
        print(f'  Encontrados {len(elementos)} elementos com "1-EMILAR"')
        
        for i, elem in enumerate(elementos[:5]):
            try:
                texto = await elem.inner_text()
                print(f'  [{i}] Texto: {texto.strip()[:50]}')
                
                # Passa o mouse
                await elem.hover()
                await page.wait_for_timeout(2000)
                
                # Pega links do submenu
                links = await page.query_selector_all('a[href*="path=1-"]')
                print(f'      Links encontrados: {len(links)}')
                
                for link in links[:10]:
                    href = await link.get_attribute('href')
                    text = await link.inner_text()
                    text = text.strip()
                    
                    match = re.search(r'path=([\d\-]+)', href)
                    if match and text:
                        path = match.group(1)
                        print(f'        - {path}: {text}')
                        
            except Exception as e:
                print(f'  Erro: {e}')
        
        # Salva screenshot para debug
        await page.screenshot(path='dados/debug/emilar_menu.png')
        print('\nScreenshot salvo em dados/debug/emilar_menu.png')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
