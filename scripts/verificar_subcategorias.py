#!/usr/bin/env python3
"""Verificar estrutura de subcategorias"""
import asyncio
from playwright.async_api import async_playwright
import re

BASE_URL = 'https://www.emilar.com.br'

paths_testar = [
    ('1-13', 'UTILIDADES-DOMESTICO'),
    ('1-22', 'LIMPEZA'),
    ('1-53', 'UTILIDADES-DOMESTICA-PLASTICOS'),
    ('1-54', 'PAPELARIA'),
    ('1-42', 'JOGO-BRINQUEIRO'),
    ('1-48', 'FERRAMENTA'),
    ('1-55', 'PRESENTE'),
    ('1-56', 'ARTIGO-DE-FESTA'),
    ('1-57', 'LINHA-PET'),
    ('1-58', 'LINHA-INFANTIL'),
    ('1-59', 'PERFUMARIA'),
]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print('=' * 70)
        print('VERIFICANDO SUBCATEGORIAS DE 1-EMILAR-IMPORT')
        print('=' * 70)
        print()
        
        for path, nome in paths_testar:
            try:
                url = f'{BASE_URL}/index.php?route=product/category&path={path}'
                await page.goto(url, wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(1500)
                
                items = await page.query_selector_all('.itembox')
                count = len(items)
                
                title = await page.title()
                cat_nome = title.split('|')[0].strip()[:40]
                
                status = '✓' if count > 0 else '✗'
                print(f'{status} {path} ({nome}): {cat_nome} - {count} produtos')
            except Exception as e:
                print(f'✗ {path}: erro - {str(e)[:30]}')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
