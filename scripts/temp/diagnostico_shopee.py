#!/usr/bin/env python3
"""
Diagnóstico completo da página Shopee Category Guide
Analisa em detalhes a estrutura da página
"""

import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


async def diagnosticar():
    print("=" * 70)
    print("DIAGNOSTICO COMPLETO - SHOPEE CATEGORY GUIDE")
    print("=" * 70)
    
    url = "https://seller.shopee.com.br/edu/category-guide/"
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
        page = await context.new_page()
        
        try:
            print(f"\n[INFO] Acessando {url}...")
            await page.goto(url, wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(5000)
            
            # 1. Informações básicas
            info = await page.evaluate("""
                () => ({
                    url: window.location.href,
                    title: document.title,
                    tables: document.querySelectorAll('table').length,
                    allTables: Array.from(document.querySelectorAll('table')).map((t, i) => ({
                        index: i,
                        rows: t.querySelectorAll('tr').length,
                        html: t.outerHTML.substring(0, 500)
                    }))
                })
            """)
            
            print(f"\n[OK] Pagina carregada")
            print(f"  URL: {info['url']}")
            print(f"  Titulo: {info['title']}")
            print(f"  Tabelas: {info['tables']}")
            
            for t in info['allTables']:
                print(f"\n  Tabela {t['index']}: {t['rows']} linhas")
                print(f"  Preview: {t['html'][:200]}...")
            
            # 2. Extrai dados da tabela com mais linhas
            dados = await page.evaluate("""
                () => {
                    const tabelas = document.querySelectorAll('table');
                    let melhorTabela = null;
                    let maxLinhas = 0;
                    
                    for (const tabela of tabelas) {
                        const linhas = tabela.querySelectorAll('tr');
                        if (linhas.length > maxLinhas) {
                            maxLinhas = linhas.length;
                            melhorTabela = tabela;
                        }
                    }
                    
                    if (!melhorTabela) return null;
                    
                    const resultado = [];
                    const linhas = melhorTabela.querySelectorAll('tr');
                    
                    for (const linha of linhas) {
                        const celulas = linha.querySelectorAll('td, th');
                        const dadosLinha = Array.from(celulas).map(c => ({
                            text: c.textContent?.trim() || '',
                            html: c.innerHTML?.substring(0, 100) || ''
                        }));
                        resultado.push(dadosLinha);
                    }
                    
                    return resultado;
                }
            """)
            
            if dados:
                print(f"\n[OK] Dados da tabela ({len(dados)} linhas):")
                for i, linha in enumerate(dados[:6]):  # Primeiras 6 linhas
                    print(f"\n  Linha {i}:")
                    for j, celula in enumerate(linha):
                        print(f"    Col {j}: {celula['text'][:50]}")
            
            # 3. Procura paginação
            paginacao = await page.evaluate("""
                () => {
                    const elementos = document.querySelectorAll(
                        '[class*="pagination"], [class*="pagina"], .ant-pagination'
                    );
                    return Array.from(elementos).slice(0, 3).map(e => ({
                        className: e.className,
                        text: e.textContent?.trim()?.substring(0, 100),
                        html: e.outerHTML?.substring(0, 200)
                    }));
                }
            """)
            
            print(f"\n[INFO] Paginacao encontrada:")
            for p in paginacao:
                print(f"  Class: {p['className']}")
                print(f"  Texto: {p['text']}")
            
            # 4. Salva HTML para análise
            html = await page.content()
            html_path = OUTPUT_DIR / "shopee_diagnostico.html"
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html)
            print(f"\n[INFO] HTML salvo: {html_path}")
            
        except Exception as e:
            print(f"[ERRO] {e}")
            import traceback
            traceback.print_exc()
        finally:
            await browser.close()
    
    print("\n" + "=" * 70)
    print("DIAGNOSTICO CONCLUIDO")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(diagnosticar())
