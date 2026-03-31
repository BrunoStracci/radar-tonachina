#!/usr/bin/env python3
"""
Script para extrair categorias do site Emilar - Versão 3
Acessa o site e interage com o menu
"""
import asyncio
from playwright.async_api import async_playwright
import re

BASE_URL = 'https://www.emilar.com.br'

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # False para ver o que está acontecendo
        page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
        
        await page.goto(BASE_URL, wait_until='networkidle')
        await page.wait_for_timeout(3000)
        
        print('=' * 70)
        print('EXTRAINDO CATEGORIAS DO SITE EMILAR')
        print('=' * 70)
        
        # Tenta encontrar e clicar no menu Departamentos
        try:
            # Procura pelo texto "Departamentos"
            menu_dept = await page.query_selector('text=Departamentos')
            if menu_dept:
                print('\nClicando no menu Departamentos...')
                await menu_dept.click()
                await page.wait_for_timeout(3000)
        except Exception as e:
            print(f'Erro ao clicar: {e}')
        
        # Pega todos os links da página
        links = await page.query_selector_all('a')
        
        categorias = {}
        for link in links:
            href = await link.get_attribute('href') or ''
            text = await link.inner_text()
            
            # Filtra apenas links de categoria
            if 'route=product/category' in href or 'path=' in href:
                match = re.search(r'path=([\d\-]+)', href)
                if match:
                    path = match.group(1)
                    text = text.strip()
                    if text and len(text) > 1:
                        categorias[path] = text
        
        # Separa em principais e subcategorias
        principais = []
        subcategorias = []
        
        for path, nome in sorted(categorias.items(), key=lambda x: x[0]):
            if '-' in path and path.count('-') == 1:
                # Path formato X-Y é subcategoria
                subcategorias.append((path, nome))
            elif '-' in path and path.count('-') > 1:
                # Path formato X-Y-Z é sub-subcategoria
                subcategorias.append((path, nome))
            else:
                # Path simples X é categoria principal
                principais.append((path, nome))
        
        print('\n📂 CATEGORIAS PRINCIPAIS:\n')
        for path, nome in principais:
            print(f'  ("{path}", "{nome}"),')
        
        print(f'\n📁 SUBCATEGORIAS ({len(subcategorias)} encontradas):\n')
        for path, nome in subcategorias:
            print(f'  ("{path}", "{nome}"),')
        
        print(f'\n\nTotal: {len(principais)} principais + {len(subcategorias)} sub = {len(categorias)} total')
        
        # Tenta pegar também de submenus clicando
        print('\n\n🔍 Verificando submenu de 1-EMILAR-IMPORT...')
        try:
            link_emilar = await page.query_selector('a[href*="path=1-"]')
            if link_emilar:
                await link_emilar.hover()
                await page.wait_for_timeout(2000)
                
                # Pega links novamente
                links2 = await page.query_selector_all('a')
                for link in links2:
                    href = await link.get_attribute('href') or ''
                    text = await link.inner_text()
                    
                    if 'path=1-' in href:
                        match = re.search(r'path=([\d\-]+)', href)
                        if match:
                            path = match.group(1)
                            text = text.strip()
                            if text and path not in categorias:
                                categorias[path] = text
                                subcategorias.append((path, text))
                                print(f'  Novo: ("{path}", "{text}"),')
        except Exception as e:
            print(f'Erro: {e}')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
