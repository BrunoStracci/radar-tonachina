#!/usr/bin/env python3
"""
Diagnostico da estrutura do Guia de Categorias Shopee
Analisa o site para entender a estrutura real dos dados
"""

import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


async def diagnosticar_site():
    """Executa diagnostico completo do site"""
    print("=" * 70)
    print("DIAGNOSTICO - GUIA DE CATEGORIAS SHOPEE")
    print("=" * 70)
    
    base_url = "https://seller.shopee.com.br/edu/category-guide/"
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080}
        )
        page = await context.new_page()
        
        try:
            print(f"\n[INFO] Acessando: {base_url}")
            await page.goto(base_url, wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(3000)
            
            # 1. Analisa estrutura HTML
            print("\n[1] ANALISANDO ESTRUTURA HTML...")
            
            info = await page.evaluate("""
                () => {
                    const info = {
                        titulo: document.title,
                        url: window.location.href,
                        tabelas: document.querySelectorAll('table').length,
                        linhas_tabela: [],
                        paginacao: null,
                        categorias_visiveis: []
                    };
                    
                    // Analisa tabelas
                    const tabelas = document.querySelectorAll('table');
                    tabelas.forEach((tabela, idx) => {
                        const linhas = tabela.querySelectorAll('tr');
                        info.linhas_tabela.push({
                            tabela_idx: idx,
                            total_linhas: linhas.length,
                            cabecalho: Array.from(linhas[0]?.querySelectorAll('th')).map(th => th.textContent?.trim())
                        });
                    });
                    
                    // Procura paginação
                    const pag_elems = document.querySelectorAll('[class*="pagina"], [class*="pagination"], .ant-pagination');
                    if (pag_elems.length > 0) {
                        info.paginacao = {
                            elementos: pag_elems.length,
                            texto: Array.from(pag_elems).slice(0, 3).map(p => p.textContent?.trim())
                        };
                    }
                    
                    // Extrai dados visiveis da primeira tabela
                    const primeira_tabela = document.querySelector('table');
                    if (primeira_tabela) {
                        const linhas = primeira_tabela.querySelectorAll('tr');
                        for (let i = 1; i < Math.min(linhas.length, 6); i++) {
                            const celulas = linhas[i]?.querySelectorAll('td');
                            if (celulas && celulas.length > 0) {
                                info.categorias_visiveis.push(
                                    Array.from(celulas).map(td => td.textContent?.trim())
                                );
                            }
                        }
                    }
                    
                    return info;
                }
            """)
            
            print(f"  Titulo: {info['titulo']}")
            print(f"  URL: {info['url']}")
            print(f"  Tabelas encontradas: {info['tabelas']}")
            
            for tabela in info['linhas_tabela']:
                print(f"\n  Tabela {tabela['tabela_idx']}:")
                print(f"    Linhas: {tabela['total_linhas']}")
                print(f"    Cabecalho: {tabela['cabecalho']}")
            
            if info['paginacao']:
                print(f"\n  Paginacao encontrada: {info['paginacao']}")
            
            print(f"\n  Dados visiveis (primeiras 5 linhas):")
            for i, row in enumerate(info['categorias_visiveis']):
                print(f"    Linha {i+1}: {row}")
            
            # 2. Testa navegação de páginas
            print("\n[2] TESTANDO NAVEGACAO DE PAGINAS...")
            
            for pagina_teste in [2, 5, 10]:
                print(f"\n  Testando pagina {pagina_teste}...")
                
                # Tenta via URL
                url_pagina = f"{base_url}?page={pagina_teste}"
                await page.goto(url_pagina, wait_until="domcontentloaded")
                await page.wait_for_timeout(2000)
                
                dados_pagina = await page.evaluate("""
                    () => {
                        const tabela = document.querySelector('table');
                        if (!tabela) return null;
                        
                        const linhas = tabela.querySelectorAll('tr');
                        const primeira_linha = linhas[1]; // Pula cabecalho
                        
                        if (!primeira_linha) return null;
                        
                        const celulas = primeira_linha.querySelectorAll('td');
                        return {
                            url: window.location.href,
                            primeira_linha: Array.from(celulas).map(td => td.textContent?.trim())
                        };
                    }
                """)
                
                if dados_pagina:
                    print(f"    URL: {dados_pagina['url']}")
                    print(f"    Primeira linha: {dados_pagina['primeira_linha']}")
                else:
                    print(f"    [AVISO] Sem dados na pagina {pagina_teste}")
            
            # 3. Salva diagnostico
            diagnostico_path = OUTPUT_DIR / "diagnostico_shopee_categorias.json"
            with open(diagnostico_path, 'w', encoding='utf-8') as f:
                json.dump(info, f, ensure_ascii=False, indent=2)
            
            print(f"\n[INFO] Diagnostico salvo em: {diagnostico_path}")
            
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
    asyncio.run(diagnosticar_site())
