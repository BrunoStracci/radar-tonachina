#!/usr/bin/env python3
"""
Script para extrair TODAS as categorias e subcategorias do site Emilar
"""
import asyncio
from playwright.async_api import async_playwright
import re

BASE_URL = 'https://www.emilar.com.br'

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        await page.goto(BASE_URL, wait_until='domcontentloaded')
        await page.wait_for_timeout(3000)
        
        # Pega o HTML da página
        html = await page.content()
        
        # Procura por todos os links de categoria no menu
        # Padrão: href="...route=product/category&path=..."
        matches = re.findall(r'href="([^"]*route=product/category[^"]*)"[^>]*>([^<]+)', html)
        
        print('=' * 70)
        print('TODAS AS CATEGORIAS E SUBCATEGORIAS DO SITE EMILAR')
        print('=' * 70)
        
        categorias = {}
        for href, text in matches:
            text = text.strip()
            match = re.search(r'path=([\d\-]+)', href)
            if match:
                path = match.group(1)
                if path not in categorias:
                    categorias[path] = text
        
        # Separa categorias principais (path simples: X) e subcategorias (path composto: X-Y)
        principais = []
        subcategorias = []
        
        for path, nome in sorted(categorias.items(), key=lambda x: x[0]):
            if '-' in path:
                # É subcategoria
                subcategorias.append((path, nome))
            else:
                # É categoria principal
                principais.append((path, nome))
        
        print('\n📂 CATEGORIAS PRINCIPAIS:\n')
        for path, nome in principais:
            print(f'  {nome}')
            print(f'    Path: {path}')
            print()
        
        print('\n📁 SUBCATEGORIAS:\n')
        for path, nome in subcategorias:
            print(f'  {nome}')
            print(f'    Path: {path}')
            print()
        
        print(f'\nTotal: {len(principais)} categorias principais + {len(subcategorias)} subcategorias = {len(categorias)} total')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
