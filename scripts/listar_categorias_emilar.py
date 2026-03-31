#!/usr/bin/env python3
"""
Script para descobrir todas as categorias do site Emilar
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
        await page.wait_for_timeout(2000)
        
        # Pega todos os links do menu
        html = await page.content()
        
        # Procura por todos os links de categoria
        matches = re.findall(r'href="([^"]*route=product/category[^"]*)"[^>]*>([^<]+)', html)
        
        print('📂 TODAS as categorias encontradas:\n')
        categorias = {}
        for href, text in matches:
            text = text.strip()
            match = re.search(r'path=([\d\-]+)', href)
            if match:
                path = match.group(1)
                if path not in categorias:
                    categorias[path] = text
        
        for path, nome in sorted(categorias.items(), key=lambda x: x[0]):
            print(f'{path}: {nome}')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
