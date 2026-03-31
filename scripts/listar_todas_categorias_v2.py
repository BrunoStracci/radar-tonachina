#!/usr/bin/env python3
"""
Script para extrair TODAS as categorias e subcategorias do site Emilar
Versão 2 - Aguarda menu carregar
"""
import asyncio
from playwright.async_api import async_playwright
import re

BASE_URL = 'https://www.emilar.com.br'

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        await page.goto(BASE_URL, wait_until='networkidle')
        await page.wait_for_timeout(5000)  # Aguarda 5 segundos para o menu carregar
        
        # Pega o HTML da página
        html = await page.content()
        
        # Salva HTML para debug
        with open('dados/debug/emilar_home.html', 'w', encoding='utf-8') as f:
            f.write(html)
        
        # Procura por todos os links de categoria
        # Tenta vários padrões
        padroes = [
            r'href="([^"]*route=product/category[^"]*)"[^>]*>([^<]+)',
            r'href=\'([^\']*route=product/category[^\']*)\'[^>]*>([^<]+)',
            r'path=([\d\-]+)[^>]*>([^<]+)',
        ]
        
        categorias = {}
        for padrao in padroes:
            matches = re.findall(padrao, html)
            for match in matches:
                if len(match) == 2:
                    href_ou_path, text = match
                    text = text.strip()
                    
                    # Extrai path
                    path_match = re.search(r'path=([\d\-]+)', href_ou_path)
                    if path_match:
                        path = path_match.group(1)
                    else:
                        path = href_ou_path
                    
                    if text and len(text) > 1 and path:
                        categorias[path] = text
        
        print('=' * 70)
        print('TODAS AS CATEGORIAS E SUBCATEGORIAS DO SITE EMILAR')
        print('=' * 70)
        
        # Separa categorias principais e subcategorias
        principais = []
        subcategorias = []
        
        for path, nome in sorted(categorias.items(), key=lambda x: x[0]):
            if '-' in path:
                subcategorias.append((path, nome))
            else:
                principais.append((path, nome))
        
        print('\n📂 CATEGORIAS PRINCIPAIS:\n')
        for path, nome in principais:
            print(f'  ("{path}", "{nome}"),')
        
        print('\n📁 SUBCATEGORIAS:\n')
        for path, nome in subcategorias:
            print(f'  ("{path}", "{nome}"),')
        
        print(f'\nTotal: {len(principais)} categorias principais + {len(subcategorias)} subcategorias')
        
        # Também tenta pegar do menu dropdown
        print('\n\n🔍 Procurando links no menu dropdown...\n')
        
        # Clica no menu "Departamentos" para abrir
        try:
            menu_btn = await page.query_selector('text=Departamentos, a:has-text("Departamentos"), .menu-toggle, [class*="menu"]')
            if menu_btn:
                await menu_btn.click()
                await page.wait_for_timeout(2000)
                
                # Pega links novamente
                html2 = await page.content()
                matches2 = re.findall(r'href="([^"]*route=product/category[^"]*)"[^>]*>([^<]+)', html2)
                
                for href, text in matches2:
                    text = text.strip()
                    match = re.search(r'path=([\d\-]+)', href)
                    if match:
                        path = match.group(1)
                        if path not in categorias:
                            categorias[path] = text
                            print(f'  Encontrado após clicar: {path} -> {text}')
        except Exception as e:
            print(f'Erro ao clicar no menu: {e}')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
