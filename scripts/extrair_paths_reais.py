#!/usr/bin/env python3
"""
Extrair TODOS os paths reais do menu de 1-EMILAR-IMPORT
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
        
        # Clica em Departamentos
        try:
            await page.click('text=Departamentos')
            await page.wait_for_timeout(2000)
        except:
            pass
        
        # Passa o mouse sobre 1-EMILAR IMPORT
        print('\nProcurando 1-EMILAR IMPORT no menu...')
        
        # Procura por elementos que contenham o texto
        elementos = await page.query_selector_all('*')
        links_categoria = []
        
        for elem in elementos:
            try:
                texto = await elem.inner_text()
                if texto and '1-EMILAR' in texto.upper():
                    # É um link?
                    tag = await elem.evaluate('el => el.tagName')
                    if tag == 'A':
                        href = await elem.get_attribute('href')
                        if href and 'path=' in href:
                            match = re.search(r'path=([\d\-]+)', href)
                            if match:
                                path = match.group(1)
                                links_categoria.append((path, texto.strip()))
                                print(f'Encontrado: {path} = {texto.strip()[:50]}')
            except:
                pass
        
        # Pega todos os links da página
        print('\nBuscando todos os links com path=1-...')
        links = await page.query_selector_all('a[href*="path=1-"]')
        
        for link in links:
            href = await link.get_attribute('href')
            text = await link.inner_text()
            text = text.strip()
            
            match = re.search(r'path=([\d\-]+)', href)
            if match:
                path = match.group(1)
                if path.startswith('1-') and text:
                    print(f'  {path}: {text}')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
