#!/usr/bin/env python3
"""
Scraper FINAL do Guia de Categorias Shopee
Extrai estrutura completa: Categoria > Sub > 3º > 4º > 5º + ID
Navega 92 páginas via clique na paginação
"""

import asyncio
import json
import csv
from pathlib import Path
from typing import List, Dict
from dataclasses import dataclass
from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeout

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


class ScraperShopeeFinal:
    def __init__(self):
        self.linhas: List[LinhaCategoria] = []
        self.base_url = "https://seller.shopee.com.br/edu/category-guide/"
        self.max_paginas = 92
        self.pagina_atual = 1
        
    async def extrair_todas_categorias(self):
        """Extrai todas as 92 páginas"""
        print("=" * 70)
        print("SCRAPER SHOPEE - GUIA DE CATEGORIAS (VERSAO FINAL)")
        print("=" * 70)
        print(f"[INFO] URL: {self.base_url}")
        print(f"[INFO] Total de paginas: {self.max_paginas}\n")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = await context.new_page()
            
            try:
                # Acessa página inicial
                await page.goto(self.base_url, wait_until="domcontentloaded", timeout=60000)
                await page.wait_for_timeout(3000)
                
                while self.pagina_atual <= self.max_paginas:
                    print(f"\n[PAGINA {self.pagina_atual}/{self.max_paginas}]")
                    
                    # Extrai dados da página
                    linhas = await self._extrair_pagina(page)
                    
                    if linhas:
                        print(f"[OK] {len(linhas)} linhas extraidas")
                        self.linhas.extend(linhas)
                        
                        # Salva progresso a cada 10 páginas
                        if self.pagina_atual % 10 == 0:
                            self._salvar_progresso()
                    else:
                        print(f"[AVISO] Nenhuma linha na pagina {self.pagina_atual}")
                    
                    # Avança para próxima página
                    if self.pagina_atual < self.max_paginas:
                        avancou = await self._proxima_pagina(page)
                        if not avancou:
                            print(f"[AVISO] Nao foi possivel avancar. Parando.")
                            break
                    
                    self.pagina_atual += 1
                    await asyncio.sleep(1.5)
                    
            except Exception as e:
                print(f"[ERRO] {e}")
                import traceback
                traceback.print_exc()
            finally:
                await browser.close()
                self._salvar_progresso()
    
    async def _extrair_pagina(self, page: Page) -> List[LinhaCategoria]:
        """Extrai dados da tabela da página atual"""
        try:
            dados = await page.evaluate("""
                () => {
                    const resultado = [];
                    
                    // Encontra todas as tabelas
                    const tabelas = document.querySelectorAll('table');
                    
                    for (const tabela of tabelas) {
                        const linhas = tabela.querySelectorAll('tr');
                        
                        // Pula a primeira linha (cabeçalho)
                        for (let i = 1; i < linhas.length; i++) {
                            const celulas = linhas[i].querySelectorAll('td');
                            
                            // Precisa ter pelo menos 6 colunas (até ID da categoria)
                            if (celulas.length >= 6) {
                                const linha = {
                                    categoria: celulas[0]?.textContent?.trim() || '',
                                    subcategoria: celulas[1]?.textContent?.trim() || '',
                                    nivel3: celulas[2]?.textContent?.trim() || '',
                                    nivel4: celulas[3]?.textContent?.trim() || '',
                                    nivel5: celulas[4]?.textContent?.trim() || '',
                                    categoria_id: celulas[5]?.textContent?.trim() || ''
                                };
                                
                                // Só adiciona se tiver pelo menos categoria ou ID
                                if (linha.categoria || linha.categoria_id) {
                                    resultado.push(linha);
                                }
                            }
                        }
                    }
                    
                    return resultado;
                }
            """)
            
            linhas = []
            for d in dados:
                linha = LinhaCategoria(
                    categoria=d['categoria'],
                    subcategoria=d['subcategoria'],
                    nivel3=d['nivel3'],
                    nivel4=d['nivel4'],
                    nivel5=d['nivel5'],
                    categoria_id=d['categoria_id'],
                    pagina=self.pagina_atual
                )
                linhas.append(linha)
            
            return linhas
            
        except Exception as e:
            print(f"[ERRO] extraindo pagina: {e}")
            return []
    
    async def _proxima_pagina(self, page: Page) -> bool:
        """Clica no botão da próxima página"""
        try:
            proxima = self.pagina_atual + 1
            
            # Tenta clicar no botão específico da próxima página via JavaScript
            clicou = await page.evaluate(f"""
                () => {{
                    // Procura por botões de paginação
                    const botoes = document.querySelectorAll(
                        '.ant-pagination-item, .pagination-item, [class*="pagination"] button, .ant-pagination-next'
                    );
                    
                    for (const botao of botoes) {{
                        const texto = botao.textContent?.trim();
                        const title = botao.getAttribute('title');
                        
                        // Verifica se é o botão da página que queremos
                        if (texto === '{proxima}' || title === '{proxima}') {{
                            botao.click();
                            return true;
                        }}
                    }}
                    
                    // Se não achou botão específico, tenta o botão "Next"
                    const btnNext = document.querySelector('.ant-pagination-next:not(.ant-pagination-disabled)');
                    if (btnNext) {{
                        btnNext.click();
                        return true;
                    }}
                    
                    return false;
                }}
            """)
            
            if clicou:
                await page.wait_for_timeout(2500)
                return True
            
            return False
            
        except Exception as e:
            print(f"[ERRO] navegando: {e}")
            return False
    
    def _salvar_progresso(self):
        """Salva progresso parcial"""
        if not self.linhas:
            return
        
        # Salva JSON
        json_path = OUTPUT_DIR / "shopee_categorias_progresso.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump([l.__dict__ for l in self.linhas], f, ensure_ascii=False, indent=2)
        
        # Salva CSV
        csv_path = OUTPUT_DIR / "shopee_categorias_progresso.csv"
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA', 'PAGINA'])
            for l in self.linhas:
                writer.writerow([l.categoria, l.subcategoria, l.nivel3, l.nivel4, l.nivel5, l.categoria_id, l.pagina])
        
        print(f"[INFO] Progresso salvo: {len(self.linhas)} linhas")
    
    def salvar_csv_final(self, filename: str = "shopee_categorias_FINAL.csv"):
        """Salva CSV final"""
        if not self.linhas:
            print("[AVISO] Nenhuma linha para salvar")
            return
        
        output_path = OUTPUT_DIR / filename
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA', 'PAGINA'])
            
            for l in self.linhas:
                writer.writerow([l.categoria, l.subcategoria, l.nivel3, l.nivel4, l.nivel5, l.categoria_id, l.pagina])
        
        print(f"\n[INFO] CSV final salvo: {output_path}")
        print(f"       Total: {len(self.linhas)} linhas")
    
    def gerar_resumo(self):
        """Gera resumo"""
        if not self.linhas:
            return
        
        cats = set(l.categoria for l in self.linhas if l.categoria)
        subcats = set(l.subcategoria for l in self.linhas if l.subcategoria)
        n3 = set(l.nivel3 for l in self.linhas if l.nivel3)
        n4 = set(l.nivel4 for l in self.linhas if l.nivel4)
        
        print("\n" + "=" * 70)
        print("RESUMO")
        print("=" * 70)
        print(f"  Total de linhas:       {len(self.linhas)}")
        print(f"  Categorias:            {len(cats)}")
        print(f"  Subcategorias:         {len(subcats)}")
        print(f"  3o nivel:              {len(n3)}")
        print(f"  4o nivel:              {len(n4)}")
        print(f"  Paginas processadas:   {self.pagina_atual - 1}")
        print("=" * 70)


async def main():
    scraper = ScraperShopeeFinal()
    
    await scraper.extrair_todas_categorias()
    
    scraper.salvar_csv_final()
    scraper.gerar_resumo()
    
    print("\n[OK] Scraping concluido!")


if __name__ == "__main__":
    asyncio.run(main())
