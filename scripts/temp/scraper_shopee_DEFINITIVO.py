#!/usr/bin/env python3
"""
Scraper DEFINITIVO do Guia de Categorias Shopee
Extrai estrutura completa de 92 páginas
"""

import asyncio
import json
import csv
from pathlib import Path
from dataclasses import dataclass
from playwright.async_api import async_playwright, Page

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


@dataclass
class LinhaCategoria:
    categoria: str = ""
    subcategoria: str = ""  
    nivel3: str = ""
    nivel4: str = ""
    nivel5: str = ""
    categoria_id: str = ""
    pagina: int = 0


class ScraperShopeeDefinitivo:
    def __init__(self):
        self.linhas: list[LinhaCategoria] = []
        self.url = "https://seller.shopee.com.br/edu/category-guide/"
        
    async def extrair(self):
        """Extrai todas as 92 páginas"""
        print("=" * 70)
        print("SCRAPER DEFINITIVO - GUIA DE CATEGORIAS SHOPEE")
        print("=" * 70)
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = await context.new_page()
            
            try:
                print(f"\n[INFO] Acessando {self.url}...")
                await page.goto(self.url, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(5000)
                
                pagina = 1
                max_paginas = 92
                
                while pagina <= max_paginas:
                    print(f"\n[PAGINA {pagina}/{max_paginas}]")
                    
                    # Extrai dados da página
                    dados = await self._extrair_dados(page, pagina)
                    if dados:
                        print(f"[OK] {len(dados)} linhas extraidas")
                        self.linhas.extend(dados)
                    else:
                        print(f"[AVISO] Sem dados na pagina {pagina}")
                    
                    # Salva a cada 10 páginas
                    if pagina % 10 == 0:
                        self._salvar_parcial()
                    
                    # Avança para próxima página
                    if pagina < max_paginas:
                        avancou = await self._proxima_pagina(page, pagina + 1)
                        if not avancou:
                            print("[AVISO] Nao foi possivel avancar. Parando.")
                            break
                        await asyncio.sleep(2)
                    
                    pagina += 1
                    
            except Exception as e:
                print(f"[ERRO] {e}")
            finally:
                await browser.close()
                self._salvar_parcial()
    
    async def _extrair_dados(self, page: Page, num_pagina: int) -> list[LinhaCategoria]:
        """Extrai dados da tabela shopee-table__body"""
        try:
            dados = await page.evaluate("""
                () => {
                    // Procura pela tabela de dados
                    const tabela = document.querySelector('.shopee-table__body') ||
                                   document.querySelectorAll('table')[1];
                    
                    if (!tabela) return [];
                    
                    const resultado = [];
                    const linhas = tabela.querySelectorAll('tr');
                    
                    for (const linha of linhas) {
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
            
            linhas = []
            for d in dados:
                if d['categoria'] or d['categoria_id']:
                    linhas.append(LinhaCategoria(
                        categoria=d['categoria'],
                        subcategoria=d['subcategoria'],
                        nivel3=d['nivel3'],
                        nivel4=d['nivel4'],
                        nivel5=d['nivel5'],
                        categoria_id=d['categoria_id'],
                        pagina=num_pagina
                    ))
            
            return linhas
            
        except Exception as e:
            print(f"[ERRO] {e}")
            return []
    
    async def _proxima_pagina(self, page: Page, proxima: int) -> bool:
        """Clica no botão da próxima página"""
        try:
            # Clica via JavaScript
            clicou = await page.evaluate(f"""
                () => {{
                    // Procura pelo botão com número específico
                    const itens = document.querySelectorAll('.shopee-pagination-item, .ant-pagination-item');
                    for (const item of itens) {{
                        if (item.textContent.trim() === '{proxima}') {{
                            item.click();
                            return true;
                        }}
                    }}
                    
                    // Tenta botão next
                    const next = document.querySelector('.shopee-pagination-next, .ant-pagination-next:not(.ant-pagination-disabled)');
                    if (next) {{
                        next.click();
                        return true;
                    }}
                    
                    return false;
                }}
            """)
            
            if clicou:
                await page.wait_for_timeout(3000)
                return True
            
            return False
            
        except Exception as e:
            print(f"[ERRO] navegacao: {e}")
            return False
    
    def _salvar_parcial(self):
        """Salva progresso"""
        if not self.linhas:
            return
        
        csv_path = OUTPUT_DIR / "shopee_categorias.csv"
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA', 'PAGINA'])
            for l in self.linhas:
                writer.writerow([l.categoria, l.subcategoria, l.nivel3, l.nivel4, l.nivel5, l.categoria_id, l.pagina])
        
        print(f"[INFO] Salvo: {len(self.linhas)} linhas")
    
    def resumo(self):
        """Mostra resumo"""
        if not self.linhas:
            return
        
        cats = len(set(l.categoria for l in self.linhas if l.categoria))
        
        print("\n" + "=" * 70)
        print("RESUMO")
        print("=" * 70)
        print(f"  Total de linhas: {len(self.linhas)}")
        print(f"  Categorias: {cats}")
        print("=" * 70)
        print(f"\n[OK] CSV salvo em: {OUTPUT_DIR / 'shopee_categorias.csv'}")


async def main():
    scraper = ScraperShopeeDefinitivo()
    await scraper.extrair()
    scraper.resumo()


if __name__ == "__main__":
    asyncio.run(main())
