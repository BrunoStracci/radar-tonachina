#!/usr/bin/env python3
"""
Continua extração de categorias Shopee da página 38 em diante
"""

import asyncio
import csv
from pathlib import Path
from playwright.async_api import async_playwright, Page

OUTPUT_DIR = Path("dados")
CSV_PATH = OUTPUT_DIR / "shopee_categorias.csv"


def carregar_existentes():
    """Carrega categorias já extraídas"""
    linhas = []
    ultima_pagina = 1
    
    if CSV_PATH.exists():
        with open(CSV_PATH, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                linhas.append(row)
                pag = int(row.get('PAGINA', 1))
                if pag > ultima_pagina:
                    ultima_pagina = pag
    
    return linhas, ultima_pagina


async def continuar_extracao():
    """Continua extração da última página"""
    linhas, ultima_pagina = carregar_existentes()
    print(f"[INFO] {len(linhas)} linhas já extraídas")
    print(f"[INFO] Última página: {ultima_pagina}")
    
    proxima_pagina = ultima_pagina + 1
    print(f"[INFO] Começando da página {proxima_pagina}\n")
    
    url = "https://seller.shopee.com.br/edu/category-guide/"
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
        page = await context.new_page()
        
        try:
            await page.goto(url, wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(5000)
            
            # Navega até a página onde paramos
            print("[INFO] Navegando até a página de retomada...")
            for p in range(2, proxima_pagina + 1):
                await _clicar_proxima(page)
                await asyncio.sleep(1.5)
            
            # Extrai páginas restantes
            for pagina in range(proxima_pagina, 93):
                print(f"\n[PAGINA {pagina}/92]")
                
                dados = await _extrair_dados(page)
                if dados:
                    print(f"[OK] {len(dados)} linhas")
                    for d in dados:
                        d['PAGINA'] = str(pagina)
                    linhas.extend(dados)
                
                # Salva a cada 5 páginas
                if pagina % 5 == 0:
                    _salvar_csv(linhas)
                
                if pagina < 92:
                    avancou = await _clicar_proxima(page)
                    if not avancou:
                        print("[AVISO] Não foi possível avançar")
                        break
                    await asyncio.sleep(2)
            
            _salvar_csv(linhas)
            
        except Exception as e:
            print(f"[ERRO] {e}")
            _salvar_csv(linhas)
        finally:
            await browser.close()
    
    print(f"\n[OK] Total: {len(linhas)} linhas")
    print(f"[INFO] CSV: {CSV_PATH}")


async def _extrair_dados(page: Page) -> list:
    """Extrai dados da tabela"""
    try:
        dados = await page.evaluate("""
            () => {
                const tabela = document.querySelector('.shopee-table__body') ||
                               document.querySelectorAll('table')[1];
                if (!tabela) return [];
                
                const resultado = [];
                for (const linha of tabela.querySelectorAll('tr')) {
                    const celulas = linha.querySelectorAll('td');
                    if (celulas.length >= 6) {
                        resultado.push({
                            'CATEGORIA': celulas[0]?.textContent?.trim() || '',
                            'SUBCATEGORIA': celulas[1]?.textContent?.trim() || '',
                            '3O_NIVEL': celulas[2]?.textContent?.trim() || '',
                            '4O_NIVEL': celulas[3]?.textContent?.trim() || '',
                            '5O_NIVEL': celulas[4]?.textContent?.trim() || '',
                            'ID_CATEGORIA': celulas[5]?.textContent?.trim() || ''
                        });
                    }
                }
                return resultado;
            }
        """)
        return dados
    except:
        return []


async def _clicar_proxima(page: Page) -> bool:
    """Clica no botão próximo"""
    try:
        await page.click('.shopee-pagination-next:not(.is-disabled)', timeout=3000)
        await page.wait_for_timeout(3000)
        return True
    except:
        try:
            await page.evaluate("() => document.querySelector('.shopee-pagination-next')?.click()")
            await page.wait_for_timeout(3000)
            return True
        except:
            return False


def _salvar_csv(linhas):
    """Salva CSV"""
    with open(CSV_PATH, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA', 'PAGINA'])
        for l in linhas:
            writer.writerow([l['CATEGORIA'], l['SUBCATEGORIA'], l['3O_NIVEL'], l['4O_NIVEL'], l['5O_NIVEL'], l['ID_CATEGORIA'], l.get('PAGINA', 1)])


if __name__ == "__main__":
    asyncio.run(continuar_extracao())
