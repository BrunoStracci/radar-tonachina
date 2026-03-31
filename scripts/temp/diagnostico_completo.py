#!/usr/bin/env python3
"""
Diagnóstico completo da estrutura da página Shopee
Encontra todos os elementos interativos
"""

import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

OUTPUT_DIR = Path("dados")


async def diagnostico_completo():
    print("=" * 70)
    print("DIAGNÓSTICO COMPLETO - ESTRUTURA DA PÁGINA")
    print("=" * 70)
    
    url = "https://seller.shopee.com.br/edu/category-guide/"
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
        
        await page.goto(url, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(5000)
        
        # Analisa toda a estrutura
        info = await page.evaluate("""
            () => {
                // Procura por elementos de paginação com vários seletores
                const seletores = [
                    '[class*="pagination"]',
                    '[class*="page"]',
                    '.ant-pagination',
                    '.shopee-pagination',
                    '.pagination',
                    '.pager',
                    '[role="navigation"]'
                ];
                
                const resultados = [];
                
                for (const seletor of seletores) {
                    const elementos = document.querySelectorAll(seletor);
                    if (elementos.length > 0) {
                        resultados.push({
                            seletor: seletor,
                            count: elementos.length,
                            primeiro: elementos[0].outerHTML.substring(0, 300)
                        });
                    }
                }
                
                // Procura por botões numéricos
                const botoes = document.querySelectorAll('button, a, span, div');
                const botoesNumericos = [];
                
                for (const btn of botoes) {
                    const texto = btn.textContent?.trim();
                    if (/^[0-9]{1,2}$/.test(texto) && parseInt(texto) <= 100) {
                        botoesNumericos.push({
                            texto: texto,
                            tag: btn.tagName,
                            class: btn.className?.substring(0, 50),
                            parent: btn.parentElement?.className?.substring(0, 50)
                        });
                    }
                }
                
                // Analisa tabelas em detalhes
                const tabelas = document.querySelectorAll('table');
                const infoTabelas = [];
                
                for (let i = 0; i < tabelas.length; i++) {
                    const tabela = tabelas[i];
                    const linhas = tabela.querySelectorAll('tr');
                    
                    infoTabelas.push({
                        index: i,
                        rows: linhas.length,
                        firstRow: linhas[0]?.outerHTML?.substring(0, 200) || 'vazio'
                    });
                }
                
                return {
                    paginacao: resultados,
                    botoesNumericos: botoesNumericos.slice(0, 20),
                    tabelas: infoTabelas
                };
            }
        """)
        
        print("\n[ELEMENTOS DE PAGINAÇÃO]")
        for r in info['paginacao']:
            print(f"\n  Seletor: {r['seletor']}")
            print(f"  Count: {r['count']}")
            print(f"  HTML: {r['primeiro']}...")
        
        print("\n[BOTÕES NUMÉRICOS]")
        for b in info['botoesNumericos']:
            print(f"  Texto: {b['texto']}, Tag: {b['tag']}, Class: {b['class']}")
        
        print("\n[TABELAS]")
        for t in info['tabelas']:
            print(f"  Tabela {t['index']}: {t['rows']} linhas")
        
        # Salva HTML completo para análise
        html = await page.content()
        with open(OUTPUT_DIR / "shopee_pagina_completa.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"\n[INFO] HTML completo salvo em: {OUTPUT_DIR / 'shopee_pagina_completa.html'}")
        
        await browser.close()
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    asyncio.run(diagnostico_completo())
