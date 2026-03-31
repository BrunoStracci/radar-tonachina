#!/usr/bin/env python3
"""Extrair categorias clicando no menu Departamentos"""
import asyncio
from playwright.async_api import async_playwright
import re

BASE_URL = 'https://www.emilar.com.br'

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
        
        print('Acessando site...')
        await page.goto(BASE_URL, wait_until='networkidle')
        await page.wait_for_timeout(3000)
        
        print('\nProcurando menu Departamentos...')
        
        # Tenta encontrar e passar o mouse sobre Departamentos
        try:
            # Procura por elementos que contenham "Departamentos"
            dept_links = await page.query_selector_all('text=Departamentos')
            print(f'{len(dept_links)} elementos com texto Departamentos encontrados')
            
            for i, link in enumerate(dept_links):
                tag_name = await link.evaluate('el => el.tagName')
                print(f'  [{i}] Tag: {tag_name}')
                
                # Passa o mouse para ativar o submenu
                await link.hover()
                await page.wait_for_timeout(2000)
                
                # Pega o HTML atualizado
                html = await page.content()
                
                # Procura por links de categoria
                matches = re.findall(r'route=product/category&amp;path=([\d\-]+)[^"]*["\']?[^>]*>([^<]+)', html)
                if matches:
                    print(f'  Encontrados {len(matches)} após hover')
                    for path, text in matches[:10]:
                        print(f'    - {path}: {text.strip()}')
        except Exception as e:
            print(f'Erro: {e}')
        
        # Tenta clicar no menu
        try:
            print('\nTentando clicar no menu...')
            await page.click('text=Departamentos')
            await page.wait_for_timeout(3000)
            
            # Pega links novamente
            links = await page.query_selector_all('a')
            print(f'\nTotal de links na página: {len(links)}')
            
            categorias = {}
            for link in links:
                href = await link.get_attribute('href') or ''
                text = await link.inner_text()
                text = text.strip()
                
                if 'path=' in href:
                    match = re.search(r'path=([\d\-]+)', href)
                    if match and text and len(text) > 1 and len(text) < 100:
                        path = match.group(1)
                        categorias[path] = text
            
            print(f'\n{len(categorias)} categorias únicas encontradas:\n')
            for path in sorted(categorias.keys()):
                print(f'  ("{path}", "{categorias[path]}"),')
                
        except Exception as e:
            print(f'Erro ao clicar: {e}')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
