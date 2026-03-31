#!/usr/bin/env python3
"""
Scraper Shopee com verificação de navegação
Garante que cada página tenha conteúdo diferente
"""

import asyncio
import csv
from pathlib import Path
from playwright.async_api import async_playwright, Page

OUTPUT_DIR = Path("dados")
CSV_PATH = OUTPUT_DIR / "shopee_categorias_v2.csv"


class ScraperShopeeV2:
    def __init__(self):
        self.linhas = []
        self.vistos = set()  # Para evitar duplicatas
        self.url = "https://seller.shopee.com.br/edu/category-guide/"
        
    async def extrair(self):
        print("=" * 70)
        print("SCRAPER SHOPEE V2 - COM VERIFICAÇÃO DE NAVEGAÇÃO")
        print("=" * 70)
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)  # Visível para debug
            context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = await context.new_page()
            
            try:
                print(f"\n[INFO] Acessando {self.url}...")
                await page.goto(self.url, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(5000)
                
                pagina = 1
                tentativas_sem_novidade = 0
                max_tentativas = 5
                
                while tentativas_sem_novidade < max_tentativas:
                    print(f"\n[PAGINA {pagina}]")
                    
                    # Extrai dados
                    dados = await self._extrair_dados(page)
                    
                    # Verifica se há dados novos
                    novos = self._contar_novos(dados)
                    
                    if novos > 0:
                        print(f"[OK] {novos} categorias novas extraídas")
                        for d in dados:
                            chave = (d['categoria'], d['subcategoria'], d['nivel3'], 
                                   d['nivel4'], d['nivel5'], d['categoria_id'])
                            if chave not in self.vistos:
                                self.vistos.add(chave)
                                d['pagina'] = pagina
                                self.linhas.append(d)
                        tentativas_sem_novidade = 0
                    else:
                        print(f"[AVISO] Nenhuma categoria nova (tentativa {tentativas_sem_novidade + 1}/{max_tentativas})")
                        tentativas_sem_novidade += 1
                    
                    # Tenta avançar
                    avancou = await self._avancar_pagina(page, pagina + 1)
                    if not avancou:
                        print("[AVISO] Não foi possível avançar")
                        break
                    
                    pagina += 1
                    await asyncio.sleep(3)
                    
                    # Salva a cada 10 páginas
                    if pagina % 10 == 0:
                        self._salvar()
                        
            except Exception as e:
                print(f"[ERRO] {e}")
                import traceback
                traceback.print_exc()
            finally:
                await browser.close()
                self._salvar()
    
    async def _extrair_dados(self, page: Page):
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
    
    def _contar_novos(self, dados):
        """Conta quantos dados são novos"""
        novos = 0
        for d in dados:
            chave = (d['categoria'], d['subcategoria'], d['nivel3'], 
                    d['nivel4'], d['nivel5'], d['categoria_id'])
            if chave not in self.vistos:
                novos += 1
        return novos
    
    async def _avancar_pagina(self, page: Page, numero):
        """Avança para próxima página com múltiplas estratégias"""
        # Estratégia 1: Clica no número específico
        try:
            seletor = f'.shopee-pagination-item[title="{numero}"]'
            await page.click(seletor, timeout=5000)
            await page.wait_for_timeout(4000)
            return True
        except:
            pass
        
        # Estratégia 2: JavaScript
        try:
            await page.evaluate(f"""
                () => {{
                    const items = document.querySelectorAll('.shopee-pagination-item');
                    for (const item of items) {{
                        if (item.getAttribute('title') === '{numero}' || 
                            item.textContent.trim() === '{numero}') {{
                            item.click();
                            return true;
                        }}
                    }}
                    // Botão next
                    const next = document.querySelector('.shopee-pagination-next:not(.is-disabled)');
                    if (next) {{
                        next.click();
                        return true;
                    }}
                    return false;
                }}
            """)
            await page.wait_for_timeout(4000)
            return True
        except:
            pass
        
        return False
    
    def _salvar(self):
        """Salva CSV"""
        if not self.linhas:
            return
        
        with open(CSV_PATH, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA', 'PAGINA'])
            for l in self.linhas:
                writer.writerow([l['categoria'], l['subcategoria'], l['nivel3'], 
                               l['nivel4'], l['nivel5'], l['categoria_id'], l.get('pagina', 0)])
        
        print(f"[INFO] Salvo: {len(self.linhas)} categorias únicas")


async def main():
    scraper = ScraperShopeeV2()
    await scraper.extrair()
    print(f"\n{'='*70}")
    print("RESUMO")
    print(f"{'='*70}")
    print(f"Total de categorias únicas: {len(scraper.linhas)}")
    print(f"Arquivo: {CSV_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
