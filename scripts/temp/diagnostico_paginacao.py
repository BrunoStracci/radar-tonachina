#!/usr/bin/env python3
"""
Diagnóstico da paginação do Guia de Categorias Shopee
Investiga por que a navegação não funciona
"""

import asyncio
from playwright.async_api import async_playwright


async def diagnosticar_paginacao():
    print("=" * 70)
    print("DIAGNÓSTICO DA PAGINAÇÃO SHOPEE")
    print("=" * 70)
    
    url = "https://seller.shopee.com.br/edu/category-guide/"
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # Visível para ver
        context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
        page = await context.new_page()
        
        try:
            print("\n[INFO] Acessando página...")
            await page.goto(url, wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(3000)
            
            # Analisa paginação em detalhes
            info = await page.evaluate("""
                () => {
                    const paginacao = document.querySelector('.shopee-pagination');
                    if (!paginacao) return null;
                    
                    return {
                        html: paginacao.outerHTML,
                        items: Array.from(paginacao.querySelectorAll('.shopee-pagination-item')).map(item => ({
                            text: item.textContent?.trim(),
                            title: item.getAttribute('title'),
                            class: item.className,
                            disabled: item.classList.contains('is-disabled')
                        })),
                        next: {
                            exists: !!document.querySelector('.shopee-pagination-next'),
                            disabled: document.querySelector('.shopee-pagination-next')?.classList?.contains('is-disabled')
                        }
                    };
                }
            """)
            
            if info:
                print("\n[ESTRUTURA DA PAGINAÇÃO]")
                print(f"Items encontrados: {len(info['items'])}")
                for item in info['items']:
                    print(f"  - Texto: '{item['text']}', Title: '{item['title']}', Disabled: {item['disabled']}")
                
                print(f"\n[Botão NEXT]")
                print(f"  Existe: {info['next']['exists']}")
                print(f"  Desabilitado: {info['next']['disabled']}")
            
            # Testa clicar no item 2
            print("\n[TESTE] Clicando no item 2...")
            
            await page.click('.shopee-pagination-item[title="2"]', timeout=5000)
            await page.wait_for_timeout(5000)
            
            # Verifica se mudou
            depois = await page.evaluate("""
                () => {
                    const tabela = document.querySelector('.shopee-table__body') || 
                                   document.querySelectorAll('table')[1];
                    const primeiraLinha = tabela?.querySelector('tr td');
                    return {
                        url: window.location.href,
                        primeiraCategoria: primeiraLinha?.textContent?.trim()
                    };
                }
            """)
            
            print(f"\n[RESULTADO APÓS CLIQUE]")
            print(f"  URL: {depois['url']}")
            print(f"  Primeira categoria: {depois['primeiraCategoria']}")
            
            # Testa botão NEXT
            print("\n[TESTE] Clicando em NEXT...")
            await page.click('.shopee-pagination-next', timeout=5000)
            await page.wait_for_timeout(5000)
            
            depois2 = await page.evaluate("""
                () => {
                    const tabela = document.querySelector('.shopee-table__body') || 
                                   document.querySelectorAll('table')[1];
                    const primeiraLinha = tabela?.querySelector('tr td');
                    return {
                        url: window.location.href,
                        primeiraCategoria: primeiraLinha?.textContent?.trim()
                    };
                }
            """)
            
            print(f"\n[RESULTADO APÓS NEXT]")
            print(f"  URL: {depois2['url']}")
            print(f"  Primeira categoria: {depois2['primeiraCategoria']}")
            
        except Exception as e:
            print(f"[ERRO] {e}")
            import traceback
            traceback.print_exc()
        finally:
            await browser.close()
    
    print("\n" + "=" * 70)
    print("DIAGNÓSTICO CONCLUÍDO")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(diagnosticar_paginacao())
