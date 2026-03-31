"""
Diagnóstico - Descobrir estrutura real de categorias do Zeinimport
"""
import asyncio
from playwright.async_api import async_playwright

URL_BASE = "https://b2b.zeinimport.com.br"

async def diagnosticar_categorias():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()
        
        # Acessa página inicial logada
        print("[1] Acessando página inicial...")
        await page.goto(URL_BASE, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(3000)
        
        # Tenta fechar popup de cookies
        try:
            await page.click('button:has-text("Entendi")', timeout=2000)
        except:
            pass
        
        # Procura o menu "TODAS AS CATEGORIAS"
        print("\n[2] Procurando menu TODAS AS CATEGORIAS...")
        
        # Tenta clicar no menu
        try:
            await page.click('text=TODAS AS CATEGORIAS', timeout=5000)
            print("   ✓ Menu clicado")
            await page.wait_for_timeout(2000)
        except Exception as e:
            print(f"   ✗ Não conseguiu clicar: {e}")
        
        # Extrai todos os links de categorias
        print("\n[3] Extraindo links de categorias...")
        
        # Procura por links que contenham /categoria/ ou /brinquedos/ etc
        links = await page.eval_on_selector_all(
            'a[href*="/brinquedos/"], a[href*="/variedades/"], a[href*="/ferramentas/"], a[href*="/pet/"], a[href*="/canecas/"], a[href*="/copos/"], a[href*="/garrafas/"], a[href*="/potes/"], a[href*="/natal/"], a[href*="/promo/"]',
            'elements => elements.map(e => ({text: e.innerText.trim(), href: e.href}))'
        )
        
        print(f"   Encontrados {len(links)} links de subcategorias:")
        
        # Remove duplicados e organiza
        urls_unicas = {}
        for link in links:
            href = link['href']
            text = link['text']
            if href and href not in urls_unicas:
                urls_unicas[href] = text
        
        # Agrupa por categoria principal
        categorias = {}
        for url, text in urls_unicas.items():
            parts = url.replace(f"{URL_BASE}/", "").split('/')
            if len(parts) >= 2:
                cat_principal = parts[0]
                subcat = parts[1]
                if cat_principal not in categorias:
                    categorias[cat_principal] = []
                categorias[cat_principal].append((subcat, url, text))
        
        # Mostra resultado
        print("\n" + "="*70)
        print("CATEGORIAS ENCONTRADAS NO SITE:")
        print("="*70)
        
        for cat, subcats in sorted(categorias.items()):
            print(f"\n📁 {cat.upper()} ({len(subcats)} subcategorias):")
            for subcat, url, text in sorted(subcats):
                print(f"   - {subcat}")
        
        # Testa uma categoria para ver quantos produtos tem
        print("\n" + "="*70)
        print("TESTANDO PRODUTOS POR CATEGORIA:")
        print("="*70)
        
        import re
        
        for cat, subcats in sorted(categorias.items())[:5]:  # Testa só as 5 primeiras
            subcat, url, text = subcats[0]
            print(f"\n📁 Testando: {cat}/{subcat}")
            
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                await page.wait_for_timeout(2000)
                
                html = await page.content()
                
                # Conta produtos
                padrao = r'data-codigo-produto=["\'](\d+)["\']'
                matches = re.findall(padrao, html)
                
                print(f"   ✓ {len(matches)} produtos encontrados")
                
                # Verifica se tem paginação
                if '?page=' in html or 'pagination' in html.lower() or 'pagina' in html.lower():
                    print(f"   ⚠ Tem paginação")
                    
            except Exception as e:
                print(f"   ✗ Erro: {e}")
        
        await browser.close()
        
        # Retorna as categorias encontradas para uso
        print("\n" + "="*70)
        print("LISTA PARA O COLETOR:")
        print("="*70)
        
        todas_urls = []
        for cat, subcats in sorted(categorias.items()):
            for subcat, url, text in sorted(subcats):
                path = url.replace(f"{URL_BASE}/", "")
                todas_urls.append(f'"{path}"')
        
        print(f"\nTotal: {len(todas_urls)} subcategorias reais encontradas")
        
        return categorias

if __name__ == "__main__":
    resultado = asyncio.run(diagnosticar_categorias())
