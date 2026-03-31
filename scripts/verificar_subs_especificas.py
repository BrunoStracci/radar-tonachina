#!/usr/bin/env python3
"""Verificar produtos em subcategorias específicas de 1-EMILAR-IMPORT"""
import asyncio
from playwright.async_api import async_playwright
import re

BASE_URL = 'https://www.emilar.com.br'

SUBS_TESTE = [
    ('1', '1-EMILAR-IMPORT (principal)'),
    ('1-2', 'Utilidades'),
    ('1-3', 'Cozinha-Bacia-Inox'),
    ('1-4', 'Garrafa-Caneca'),
    ('1-5', 'Suporte-Celular'),
    ('1-6', 'Organizador'),
    ('1-7', 'Curticula'),
    ('1-8', 'Banheiro'),
    ('1-9', 'Pets'),
    ('1-10', 'Meias'),
]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print('=' * 70)
        print('VERIFICANDO SUBCATEGORIAS ESPECÍFICAS DE 1-EMILAR-IMPORT')
        print('=' * 70)
        print()
        
        for path, nome in SUBS_TESTE:
            try:
                url = f'{BASE_URL}/index.php?route=product/category&path={path}'
                await page.goto(url, wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(2000)
                
                html = await page.content()
                
                # Pega o total de produtos
                match = re.search(r'total de <strong>(\d+)</strong>', html, re.IGNORECASE)
                if match:
                    total = int(match.group(1))
                    paginas = (total + 95) // 96
                    print(f'{path} ({nome}): {total} produtos ({paginas} páginas)')
                else:
                    items = await page.query_selector_all('.itembox')
                    print(f'{path} ({nome}): ~{len(items)} produtos (estimado)')
                    
            except Exception as e:
                print(f'{path}: ERRO - {str(e)[:40]}')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
