#!/usr/bin/env python3
"""
Scraper Shopee - Versão com múltiplas estratégias de navegação
Tenta diferentes abordagens para navegar pelas páginas
"""

import asyncio
import csv
from pathlib import Path
from playwright.async_api import async_playwright, Page

OUTPUT_DIR = Path("dados")
CSV_PATH = OUTPUT_DIR / "shopee_categorias_final.csv"


class ScraperShopeeMultiStrategia:
    def __init__(self):
        self.linhas = []
        self.vistos = set()
        self.url = "https://seller.shopee.com.br/edu/category-guide/"
        
    async def extrair(self):
        print("=" * 70)
        print("SCRAPER SHOPEE - MULTI-ESTRATÉGIA")
        print("=" * 70)
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
            
            try:
                await page.goto(self.url, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(5000)
                
                pagina = 1
                sem_novidades = 0
                
                while sem_novidades < 3 and pagina <= 92:
                    print(f"\n[PÁGINA {pagina}]")
                    
                    # Extrai dados
                    dados = await self._extrair(page)
                    novos = self._salvar_novos(dados, pagina)
                    
                    if novos > 0:
                        print(f"[OK] {novos} categorias novas")
                        sem_novidades = 0
                    else:
                        print(f"[AVISO] Sem novidades (tentativa {sem_novidades + 1}/3)")
                        sem_novidades += 1
                    
                    # Tenta avançar com múltiplas estratégias
                    avancou = await self._avancar(page, pagina + 1)
                    if not avancou:
                        print("[INFO] Não foi possível avançar mais")
                        break
                    
                    pagina += 1
                    await asyncio.sleep(2)
                    
                    if pagina % 10 == 0:
                        self._salvar_csv()
                        
            except Exception as e:
                print(f"[ERRO] {e}")
            finally:
                await browser.close()
                self._salvar_csv()
    
    async def _extrair(self, page: Page):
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
        except:
            return []
    
    def _salvar_novos(self, dados, pagina):
        """Salva apenas dados novos"""
        novos = 0
        for d in dados:
            chave = (d['categoria'], d['subcategoria'], d['nivel3'], 
                    d['nivel4'], d['nivel5'], d['categoria_id'])
            if chave not in self.vistos and d['categoria']:
                self.vistos.add(chave)
                d['pagina'] = pagina
                self.linhas.append(d)
                novos += 1
        return novos
    
    async def _avancar(self, page: Page, numero: int):
        """Tenta múltiplas estratégias de navegação"""
        estrategias = [
            # Estratégia 1: Seletor específico por title
            f'.shopee-pagination-item[title="{numero}"]',
            # Estratégia 2: Seletor por texto
            f'.shopee-pagination-item:has-text("{numero}")',
            # Estratégia 3: Botão next
            '.shopee-pagination-next:not(.is-disabled)',
            # Estratégia 4: Último item ativo + 1
            '.shopee-pagination-item.is-active + .shopee-pagination-item',
        ]
        
        for seletor in estrategias:
            try:
                await page.click(seletor, timeout=3000)
                await page.wait_for_timeout(3000)
                return True
            except:
                continue
        
        # Estratégia 5: JavaScript direto
        try:
            await page.evaluate(f"""
                () => {{
                    // Procura por item com número específico
                    const items = document.querySelectorAll('.shopee-pagination-item');
                    for (const item of items) {{
                        if (item.getAttribute('title') == '{numero}' || 
                            item.textContent.trim() == '{numero}') {{
                            item.click();
                            return true;
                        }}
                    }}
                    // Tenta botão next
                    const next = document.querySelector('.shopee-pagination-next:not(.is-disabled)');
                    if (next) {{
                        next.click();
                        return true;
                    }}
                    return false;
                }}
            """)
            await page.wait_for_timeout(3000)
            return True
        except:
            pass
        
        return False
    
    def _salvar_csv(self):
        """Salva CSV"""
        if not self.linhas:
            return
        
        with open(CSV_PATH, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA', 'PAGINA'])
            for l in self.linhas:
                writer.writerow([l['categoria'], l['subcategoria'], l['nivel3'], 
                               l['nivel4'], l['nivel5'], l['categoria_id'], l.get('pagina', 0)])
        
        print(f"[INFO] CSV atualizado: {len(self.linhas)} categorias únicas")


async def main():
    scraper = ScraperShopeeMultiStrategia()
    await scraper.extrair()
    
    print(f"\n{'='*70}")
    print("RESUMO FINAL")
    print(f"{'='*70}")
    print(f"Total de categorias únicas: {len(scraper.linhas)}")
    print(f"Arquivo: {CSV_PATH}")
    
    # Estatísticas
    if scraper.linhas:
        cats = set(l['categoria'] for l in scraper.linhas)
        print(f"Categorias principais: {len(cats)}")
        for c in sorted(cats):
            count = sum(1 for l in scraper.linhas if l['categoria'] == c)
            print(f"  - {c}: {count} itens")


if __name__ == "__main__":
    asyncio.run(main())
