#!/usr/bin/env python3
"""
Análise da página de produto Emilar - Extrai estrutura completa
"""
import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

BASE_URL = "https://www.emilar.com.br"
EMAIL = "tonachina.marketplaces@gmail.com"
SENHA = "Restrito#66"

# Produto de teste
PRODUTO_URL = "https://www.emilar.com.br/3751-BRINQUEDO-BORRACHA-OSSO-PINTADO-ZN0036"

async def analisar_produto():
    print("=" * 70)
    print("ANÁLISE DE PÁGINA DE PRODUTO EMILAR")
    print("=" * 70)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()
        
        # Login
        print("\n[1] Realizando login...")
        await page.goto(f"{BASE_URL}/index.php?route=account/login", wait_until="networkidle")
        await page.wait_for_timeout(2000)
        await page.fill('input[name="email_login"]', EMAIL)
        await page.fill('input[name="password"]', SENHA)
        await page.click('button[type="submit"]')
        await page.wait_for_timeout(3000)
        print("  ✓ Login realizado")
        
        # Acessa página de produto
        print(f"\n[2] Acessando produto: {PRODUTO_URL}")
        await page.goto(PRODUTO_URL, wait_until="domcontentloaded")
        await page.wait_for_timeout(5000)
        
        # Verifica se foi redirecionado
        url_atual = page.url
        if url_atual != PRODUTO_URL:
            print(f"  ⚠️ Redirecionado para: {url_atual}")
            print("  Tentando novamente com navegação direta...")
            await page.goto(PRODUTO_URL, wait_until="load")
            await page.wait_for_timeout(3000)
        
        html = await page.content()
        soup = BeautifulSoup(html, 'html.parser')
        
        # Salva HTML
        with open('dados/debug/emilar_produto_detalhe.html', 'w', encoding='utf-8') as f:
            f.write(html)
        print("  ✓ HTML salvo em: dados/debug/emilar_produto_detalhe.html")
        
        # 1. Título
        print("\n[3] Extraindo dados...")
        h1 = soup.find('h1')
        if h1:
            print(f"  Título (H1): {h1.text.strip()}")
        
        # 2. Preço
        preco_elem = soup.find(['span', 'div'], class_=lambda x: x and 'price' in x.lower() if x else False)
        if preco_elem:
            print(f"  Preço: {preco_elem.text.strip()}")
        
        # 3. SKU/Código
        sku = soup.find(string=lambda text: 'SKU' in text if text else False)
        if sku:
            print(f"  SKU: {sku}")
        
        codigo = soup.find(string=lambda text: 'Cód.' in text if text else False)
        if codigo:
            print(f"  Código: {codigo}")
        
        # 4. Descrição
        desc = soup.find('div', {'id': 'tab-description'})
        if desc:
            print(f"  Descrição: {desc.text[:200]}...")
        
        # 5. Atributos específicos
        atributos = ['COMPOSIÇÃO', 'TAMANHO', 'CONTÉM', 'COR', 'VALIDADE', 'REFERÊNCIA', 'CÓDIGO DE BARRAS']
        print("\n[4] Buscando atributos específicos:")
        for attr in atributos:
            elem = soup.find(string=lambda text: attr in text if text else False)
            if elem:
                # Pega o texto seguinte
                parent = elem.parent
                if parent:
                    texto_completo = parent.text.strip()
                    print(f"  {texto_completo[:100]}")
        
        # 6. Tabela de atributos
        print("\n[5] Buscando tabelas de atributos:")
        tabelas = soup.find_all('table')
        for i, tabela in enumerate(tabelas[:3]):
            print(f"  Tabela {i+1}:")
            linhas = tabela.find_all('tr')
            for linha in linhas[:5]:
                cols = linha.find_all(['td', 'th'])
                texto = ' | '.join([c.text.strip() for c in cols])
                if texto:
                    print(f"    {texto[:80]}")
        
        # 7. Divs com informações
        print("\n[6] Buscando divs informativas:")
        divs_info = soup.find_all('div', class_=lambda x: x and any(term in x.lower() for term in ['info', 'attr', 'spec', 'detail']) if x else False)
        for div in divs_info[:5]:
            texto = div.text.strip()
            if len(texto) > 20 and len(texto) < 200:
                print(f"  {texto[:100]}")
        
        # Screenshot
        await page.screenshot(path="dados/debug/emilar_produto_screenshot.png")
        print("\n  ✓ Screenshot salvo")
        
        await browser.close()
        
        print("\n" + "=" * 70)
        print("ANÁLISE CONCLUÍDA")
        print("=" * 70)

if __name__ == "__main__":
    asyncio.run(analisar_produto())
