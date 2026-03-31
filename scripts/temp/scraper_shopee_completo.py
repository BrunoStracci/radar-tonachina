#!/usr/bin/env python3
"""
Scraper COMPLETO do Guia de Categorias Shopee
Versão com navegação robusta via múltiplas estratégias
"""

import asyncio
import csv
from pathlib import Path
from playwright.async_api import async_playwright, Page

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


class ScraperShopeeCompleto:
    def __init__(self):
        self.linhas = []
        self.url = "https://seller.shopee.com.br/edu/category-guide/"
        
    async def extrair(self):
        print("=" * 70)
        print("SCRAPER COMPLETO - CATEGORIAS SHOPEE (92 PAGINAS)")
        print("=" * 70)
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)  # Visível para debug
            context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = await context.new_page()
            
            try:
                print(f"\n[INFO] Acessando {self.url}...")
                await page.goto(self.url, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(5000)
                
                # Muda para 48 itens por página para extrair mais rápido
                await self._mudar_itens_por_pagina(page)
                
                pagina = 1
                max_paginas = 92  # Todas as páginas
                
                while pagina <= max_paginas:
                    print(f"\n[PAGINA {pagina}]")
                    
                    # Extrai dados
                    dados = await self._extrair_dados(page)
                    if dados:
                        print(f"[OK] {len(dados)} linhas extraidas")
                        for d in dados:
                            d['pagina'] = pagina
                        self.linhas.extend(dados)
                    
                    # Salva progresso
                    if pagina % 5 == 0:
                        self._salvar()
                    
                    # Avança
                    if pagina < max_paginas:
                        avancou = await self._proxima(page, pagina + 1)
                        if not avancou:
                            print("[AVISO] Nao foi possivel avancar")
                            break
                        await asyncio.sleep(3)
                    
                    pagina += 1
                    
            except Exception as e:
                print(f"[ERRO] {e}")
                import traceback
                traceback.print_exc()
            finally:
                await browser.close()
                self._salvar()
    
    async def _mudar_itens_por_pagina(self, page: Page):
        """Muda para 48 itens por página"""
        try:
            await page.click('.shopee-pagination-sizes .shopee-select', timeout=5000)
            await page.wait_for_timeout(1000)
            
            opcoes = await page.query_selector_all('.shopee-select-dropdown__item')
            for opcao in opcoes:
                texto = await opcao.inner_text()
                if '48' in texto:
                    await opcao.click()
                    await page.wait_for_timeout(3000)
                    print("[OK] Alterado para 48 itens por pagina")
                    return
        except Exception as e:
            print(f"[AVISO] Nao foi possivel mudar itens por pagina: {e}")
    
    async def _extrair_dados(self, page: Page) -> list:
        """Extrai dados da tabela"""
        try:
            return await page.evaluate("""
                () => {
                    const tabela = document.querySelector('.shopee-table__body') ||
                                   document.querySelectorAll('table')[1];
                    if (!tabela) return [];
                    
                    const resultado = [];
                    for (const linha of tabela.querySelectorAll('tr')) {
                        const celulas = linha.querySelectorAll('td');
                        if (celulas.length >= 6) {
                            resultado.push({
                                categoria: celulas[0]?.textContent?.trim() || '',
                                subcategoria: celulas[1]?.textContent?.trim() || '',
                                nivel3: celulas[2]?.textContent?.trim() || '',
                                nivel4: celulas[3]?.textContent?.trim() || '',
                                nivel5: celulas[4]?.textContent?.trim() || '',
                                categoria_id: celulas[5]?.textContent?.trim() || ''
                            });
                        }
                    }
                    return resultado;
                }
            """)
        except Exception as e:
            print(f"[ERRO] {e}")
            return []
    
    async def _proxima(self, page: Page, num: int) -> bool:
        """Navega para próxima página"""
        try:
            # Estratégia 1: Clica no número
            await page.click(f'.shopee-pagination-item:has-text("{num}")', timeout=3000)
            await page.wait_for_timeout(3000)
            return True
        except:
            pass
        
        try:
            # Estratégia 2: Botão next
            await page.click('.shopee-pagination-next:not(.is-disabled)', timeout=3000)
            await page.wait_for_timeout(3000)
            return True
        except:
            pass
        
        try:
            # Estratégia 3: Via JavaScript
            await page.evaluate(f"""
                () => {{
                    const items = document.querySelectorAll('.shopee-pagination-item');
                    for (const item of items) {{
                        if (item.textContent.trim() === '{num}') {{
                            item.click();
                            return;
                        }}
                    }}
                }}
            """)
            await page.wait_for_timeout(3000)
            return True
        except:
            pass
        
        return False
    
    def _salvar(self):
        """Salva CSV"""
        if not self.linhas:
            return
        
        path = OUTPUT_DIR / "shopee_categorias.csv"
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA', 'PAGINA'])
            for l in self.linhas:
                writer.writerow([l['categoria'], l['subcategoria'], l['nivel3'], l['nivel4'], l['nivel5'], l['categoria_id'], l['pagina']])
        
        print(f"[INFO] Salvo: {len(self.linhas)} linhas")


async def main():
    scraper = ScraperShopeeCompleto()
    await scraper.extrair()
    print(f"\n[OK] Total: {len(scraper.linhas)} linhas extraidas")
    print(f"[INFO] Arquivo: {OUTPUT_DIR / 'shopee_categorias.csv'}")


if __name__ == "__main__":
    asyncio.run(main())
