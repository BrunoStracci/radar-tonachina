#!/usr/bin/env python3
"""
Verificar subcategorias na página de categoria 1-EMILAR-IMPORT
"""
import asyncio
from playwright.async_api import async_playwright
import re

BASE_URL = 'https://www.emilar.com.br'

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print('Acessando categoria 1-EMILAR-IMPORT...')
        url = f'{BASE_URL}/index.php?route=product/category&path=1'
        await page.goto(url, wait_until='networkidle')
        await page.wait_for_timeout(3000)
        
        # Procura por links de subcategoria na página
        print('\nProcurando subcategorias na página...')
        
        # Tenta vários seletores possíveis
        seletores = [
            '.category-list a',
            '.subcategory a', 
            '.refine-category a',
            '.box-category a',
            '#content a[href*="path=1-"]',
            'a[href*="path=1-"]',
        ]
        
        for seletor in seletores:
            links = await page.query_selector_all(seletor)
            if len(links) > 0:
                print(f'\nSeletor "{seletor}" encontrou {len(links)} links:')
                for link in links[:15]:  # Limita a 15
                    href = await link.get_attribute('href') or ''
                    text = await link.inner_text()
                    text = text.strip()
                    
                    match = re.search(r'path=([\d\-]+)', href)
                    if match and text:
                        path = match.group(1)
                        if path != '1' and path.startswith('1-'):
                            print(f'  {path}: {text}')
        
        # Salva HTML para análise
        html = await page.content()
        with open('dados/debug/emilar_categoria_1.html', 'w', encoding='utf-8') as f:
            f.write(html)
        print('\nHTML salvo em dados/debug/emilar_categoria_1.html')
        
        # Procura no HTML por padrões de subcategoria
        print('\nProcurando no HTML por padrões...')
        matches = re.findall(r'path=1-(\d+)[^"\'>]*[>\'"][^<]*>([^<]+)', html)
        for num, text in matches[:20]:
            text = text.strip()
            if text and len(text) > 1:
                print(f'  1-{num}: {text}')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
