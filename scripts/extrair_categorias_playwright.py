#!/usr/bin/env python3
"""Extrair categorias do site Emilar usando Playwright"""
import asyncio
from playwright.async_api import async_playwright
import re

BASE_URL = 'https://www.emilar.com.br'

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print('Acessando site...')
        await page.goto(BASE_URL, wait_until='networkidle')
        await page.wait_for_timeout(5000)
        
        # Pega todo o HTML renderizado
        html = await page.content()
        
        print(f'HTML carregado: {len(html)} caracteres')
        
        # Salva para debug
        with open('dados/debug/emilar_home_rendered.html', 'w', encoding='utf-8') as f:
            f.write(html)
        
        # Tenta vários padrões de regex
        padroes = [
            r'route=product/category&amp;path=([\d\-]+)[^\"]*["\']?[^>]*>([^<]+)',
            r'route=product/category&path=([\d\-]+)[^\"]*["\']?[^>]*>([^<]+)',
            r'category&amp;path=([\d\-]+)[^\"]*["\']?[^>]*>([^<]+)',
            r'category&path=([\d\-]+)[^\"]*["\']?[^>]*>([^<]+)',
            r'path=([\d\-]+)[^\"]*["\']?[^>]*>([^<]{2,50})',
        ]
        
        categorias = {}
        for padrao in padroes:
            matches = re.findall(padrao, html)
            for path, text in matches:
                text = text.strip()
                if text and len(text) > 1 and not text.startswith('<'):
                    categorias[path] = text
        
        print(f'\n{len(categorias)} categorias encontradas via regex')
        
        # Tenta pegar via seletores também
        print('\nTentando via seletores CSS...')
        links = await page.query_selector_all('a[href*="path="]')
        print(f'{len(links)} links com path encontrados')
        
        for link in links[:50]:  # Limita para não ficar lento
            href = await link.get_attribute('href') or ''
            text = await link.inner_text()
            text = text.strip()
            
            match = re.search(r'path=([\d\-]+)', href)
            if match and text:
                path = match.group(1)
                if path not in categorias:
                    categorias[path] = text
        
        print(f'\n{len(categorias)} categorias totais')
        
        # Separa em principais e subcategorias
        principais = []
        subcategorias = []
        
        for path, nome in sorted(categorias.items(), key=lambda x: x[0]):
            if '-' in path:
                subcategorias.append((path, nome))
            else:
                principais.append((path, nome))
        
        print('\n' + '=' * 70)
        print('📂 CATEGORIAS PRINCIPAIS:')
        print('=' * 70)
        for path, nome in principais:
            print(f'  ("{path}", "{nome}"),')
        
        print('\n' + '=' * 70)
        print('📁 SUBCATEGORIAS:')
        print('=' * 70)
        for path, nome in subcategorias:
            print(f'  ("{path}", "{nome}"),')
        
        print(f'\n\nTotal: {len(principais)} principais + {len(subcategorias)} sub = {len(categorias)} total')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
