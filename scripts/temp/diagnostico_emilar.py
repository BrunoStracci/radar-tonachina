#!/usr/bin/env python3
"""
Diagnóstico do site Emilar - Análise de estrutura
"""
import asyncio
import json
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

BASE_URL = "https://www.emilar.com.br"
CATEGORIA_URL = f"{BASE_URL}/1-1-EMILAR-IMPORT"

async def diagnosticar_emilar():
    print("=" * 60)
    print("DIAGNÓSTICO EMILAR")
    print("=" * 60)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1920, "height": 1080})
        
        # 1. Analisa página de categoria
        print("\n[1] Analisando categoria principal...")
        await page.goto(CATEGORIA_URL, wait_until="networkidle")
        await page.wait_for_timeout(3000)
        
        html = await page.content()
        soup = BeautifulSoup(html, 'html.parser')
        
        # Conta produtos
        produtos = soup.find_all('div', class_='product-thumb') or soup.find_all('div', class_='product-layout')
        print(f"   Produtos encontrados na página: {len(produtos)}")
        
        # 2. Verifica estrutura de produto
        if produtos:
            print("\n[2] Analisando estrutura de produto...")
            prod = produtos[0]
            
            # Título
            titulo = prod.find('h4') or prod.find('h3') or prod.find('a', class_='product-title')
            print(f"   Título: {titulo.text.strip() if titulo else 'N/A'}")
            
            # Preço
            preco = prod.find('span', class_='price') or prod.find('p', class_='price')
            print(f"   Preço: {preco.text.strip() if preco else 'N/A'}")
            
            # Imagem
            img = prod.find('img')
            if img:
                src = img.get('src') or img.get('data-src')
                print(f"   Imagem: {src if src else 'N/A'}")
            
            # Link
            link = prod.find('a')
            if link and link.get('href'):
                print(f"   Link: {link.get('href')}")
        
        # 3. Verifica paginação
        print("\n[3] Verificando paginação...")
        paginacao = soup.find('ul', class_='pagination') or soup.find('div', class_='pagination')
        if paginacao:
            paginas = paginacao.find_all('a')
            print(f"   Páginas encontradas: {len(paginas)}")
        else:
            print("   Sem paginação visível")
        
        # 4. Analisa página de produto individual
        print("\n[4] Analisando página de produto...")
        try:
            # Pega link do primeiro produto
            if produtos:
                link_prod = produtos[0].find('a', href=True)
                if link_prod:
                    url_prod = link_prod['href']
                    if not url_prod.startswith('http'):
                        url_prod = BASE_URL + '/' + url_prod.lstrip('/')
                    
                    await page.goto(url_prod, wait_until="networkidle")
                    await page.wait_for_timeout(2000)
                    
                    html_prod = await page.content()
                    soup_prod = BeautifulSoup(html_prod, 'html.parser')
                    
                    # Título
                    h1 = soup_prod.find('h1')
                    print(f"   Título H1: {h1.text.strip() if h1 else 'N/A'}")
                    
                    # SKU/Código
                    sku_elem = soup_prod.find(string=lambda text: 'SKU' in text if text else False)
                    if sku_elem:
                        print(f"   SKU encontrado: {sku_elem}")
                    
                    # Preço detalhado
                    preco_elem = soup_prod.find('span', class_='price-new') or soup_prod.find('span', class_='price') or soup_prod.find('h2', class_='price')
                    print(f"   Preço na página: {preco_elem.text.strip() if preco_elem else 'N/A'}")
                    
                    # Descrição
                    desc = soup_prod.find('div', class_='description') or soup_prod.find('div', {'id': 'tab-description'})
                    if desc:
                        print(f"   Descrição: {desc.text[:100]}...")
                    
                    # Dimensões/Peso
                    dims = soup_prod.find(string=lambda text: 'Dimensões' in text if text else False)
                    if dims:
                        print(f"   Dimensões: {dims}")
                    
                    # Imagem principal
                    img_main = soup_prod.find('img', class_='img-responsive') or soup_prod.find('a', class_='thumbnail')
                    if img_main:
                        img_src = img_main.get('src') or img_main.get('href')
                        print(f"   Imagem principal: {img_src}")
                    
        except Exception as e:
            print(f"   Erro: {e}")
        
        # 5. Verifica necessidade de login
        print("\n[5] Verificando necessidade de login...")
        login_link = soup.find('a', href=lambda x: x and 'account/login' in x if x else False)
        if login_link:
            print(f"   Link de login encontrado: {login_link.text.strip()}")
            print("   ⚠️  Site provavelmente requer login para preços")
        
        # Salva HTML de debug
        print("\n[6] Salvando HTML de debug...")
        with open('dados/debug/emilar_categoria.html', 'w', encoding='utf-8') as f:
            f.write(html)
        print("   HTML salvo em: dados/debug/emilar_categoria.html")
        
        await browser.close()
        
        print("\n" + "=" * 60)
        print("DIAGNÓSTICO CONCLUÍDO")
        print("=" * 60)

if __name__ == "__main__":
    asyncio.run(diagnosticar_emilar())
