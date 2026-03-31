#!/usr/bin/env python3
"""
Comparar produtos entre categoria principal e subcategorias
"""
import asyncio
from playwright.async_api import async_playwright

BASE_URL = 'https://www.emilar.com.br'

async def get_primeiros_produtos(page, path, num=5):
    """Pega os primeiros N produtos de uma categoria"""
    url = f'{BASE_URL}/index.php?route=product/category&path={path}'
    await page.goto(url, wait_until='domcontentloaded', timeout=15000)
    await page.wait_for_timeout(2000)
    
    produtos = []
    items = await page.query_selector_all('.itembox')
    
    for item in items[:num]:
        try:
            # Pega título
            titulo_elem = await item.query_selector('.itembox-title')
            titulo = await titulo_elem.inner_text() if titulo_elem else ''
            titulo = titulo.strip()
            
            # Pega código
            codigo_elem = await item.query_selector('.itembox-model')
            codigo = await codigo_elem.inner_text() if codigo_elem else ''
            codigo = codigo.strip()
            
            produtos.append((titulo, codigo))
        except:
            pass
    
    return produtos

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print('=' * 70)
        print('COMPARANDO PRODUTOS - CATEGORIA 1 vs SUBCATEGORIAS')
        print('=' * 70)
        
        # Pega produtos da categoria principal 1
        print('\n📂 Categoria 1 (1-EMILAR-IMPORT):')
        produtos_1 = await get_primeiros_produtos(page, '1', 5)
        for titulo, codigo in produtos_1:
            print(f'  - {codigo}: {titulo[:40]}')
        
        # Compara com subcategorias
        subcategorias = [
            ('1-2', 'Utilidades'),
            ('1-3', 'Cozinha'),
            ('1-4', 'Garrafa-Caneca'),
            ('1-13', 'Utilidades-Domestico'),
        ]
        
        for path, nome in subcategorias:
            print(f'\n📁 Subcategoria {path} ({nome}):')
            produtos_sub = await get_primeiros_produtos(page, path, 5)
            
            # Compara se são iguais
            iguais = all(p1 == p2 for p1, p2 in zip(produtos_1, produtos_sub))
            
            if iguais:
                print('  ⚠️ MESMOS produtos da categoria principal!')
            else:
                for titulo, codigo in produtos_sub:
                    print(f'  - {codigo}: {titulo[:40]}')
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
