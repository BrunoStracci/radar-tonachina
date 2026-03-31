#!/usr/bin/env python3
"""
Scraper Shopee - Exploração completa com filtros
Tenta usar filtros de categoria para extrair mais dados
"""

import asyncio
import csv
from pathlib import Path
from playwright.async_api import async_playwright, Page

OUTPUT_DIR = Path("dados")
CSV_PATH = OUTPUT_DIR / "shopee_categorias_exploracao.csv"


class ScraperExploracao:
    def __init__(self):
        self.todas_categorias = []
        self.url = "https://seller.shopee.com.br/edu/category-guide/"
        
    async def explorar(self):
        print("=" * 70)
        print("SCRAPER SHOPEE - EXPLORAÇÃO COMPLETA")
        print("=" * 70)
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
            
            try:
                await page.goto(self.url, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(3000)
                
                # 1. Extrai dados iniciais
                print("\n[1] Extraindo dados iniciais...")
                dados = await self._extrair(page)
                print(f"[OK] {len(dados)} categorias na página inicial")
                self.todas_categorias.extend(dados)
                
                # 2. Tenta mudar itens por página para 48
                print("\n[2] Tentando mudar para 48 itens por página...")
                await self._mudar_48(page)
                dados48 = await self._extrair(page)
                print(f"[OK] {len(dados48)} categorias com 48 itens")
                self._merge(dados48)
                
                # 3. Tenta rolar para ver mais
                print("\n[3] Rolando página...")
                await page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(2000)
                
                # 4. Tenta interagir com dropdowns/filtros
                print("\n[4] Procurando filtros...")
                filtros = await page.query_selector_all('input[type="text"], .shopee-select, select')
                print(f"[INFO] {len(filtros)} elementos de filtro encontrados")
                
                # 5. Salva resultado
                self._salvar()
                
            except Exception as e:
                print(f"[ERRO] {e}")
                import traceback
                traceback.print_exc()
            finally:
                await browser.close()
                self._salvar()
    
    async def _extrair(self, page: Page):
        """Extrai dados"""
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
        except:
            return []
    
    async def _mudar_48(self, page: Page):
        """Tenta mudar para 48 itens por página"""
        try:
            # Clica no dropdown
            await page.click('.shopee-pagination-sizes .shopee-select', timeout=3000)
            await page.wait_for_timeout(1000)
            
            # Clica na opção 48
            await page.click('.shopee-select-dropdown__item:has-text("48")', timeout=3000)
            await page.wait_for_timeout(3000)
        except:
            pass
    
    def _merge(self, novos):
        """Adiciona apenas categorias novas"""
        vistos = set((c['categoria'], c['categoria_id']) for c in self.todas_categorias)
        for n in novos:
            chave = (n['categoria'], n['categoria_id'])
            if chave not in vistos and n['categoria']:
                vistos.add(chave)
                self.todas_categorias.append(n)
    
    def _salvar(self):
        """Salva CSV"""
        if not self.todas_categorias:
            return
        
        with open(CSV_PATH, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA'])
            for c in self.todas_categorias:
                writer.writerow([c['categoria'], c['subcategoria'], c['nivel3'], 
                               c['nivel4'], c['nivel5'], c['categoria_id']])
        
        print(f"\n[OK] CSV salvo: {CSV_PATH}")
        print(f"   Total: {len(self.todas_categorias)} categorias únicas")
        
        # Agrupa por categoria principal
        from collections import Counter
        cats = Counter(c['categoria'] for c in self.todas_categorias)
        print(f"\n[CATEGORIAS PRINCIPAIS]")
        for cat, count in cats.most_common():
            print(f"   - {cat}: {count}")


async def main():
    scraper = ScraperExploracao()
    await scraper.explorar()
    
    print(f"\n{'='*70}")
    print("EXPLORAÇÃO CONCLUÍDA")
    print(f"{'='*70}")
    print(f"Total extraído: {len(scraper.todas_categorias)} categorias")
    print(f"Nota: A navegação de páginas não está funcionando corretamente.")
    print(f"O site pode requerer autenticação ou ter proteções contra scraping.")


if __name__ == "__main__":
    asyncio.run(main())
