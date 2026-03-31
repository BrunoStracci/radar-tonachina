#!/usr/bin/env python3
"""
Scraper CORRIGIDO do Guia de Categorias Shopee
Navega por clique na paginação e extrai estrutura hierárquica completa
"""

import asyncio
import json
import csv
import re
from pathlib import Path
from typing import List, Dict
from dataclasses import dataclass
from playwright.async_api import async_playwright, Page

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


@dataclass
class CategoriaShopee:
    categoria: str = ""
    subcategoria: str = ""  
    nivel3: str = ""
    nivel4: str = ""
    nivel5: str = ""
    categoria_id: str = ""
    pagina: int = 0


class ScraperShopeeCorrigido:
    def __init__(self):
        self.categorias: List[CategoriaShopee] = []
        self.base_url = "https://seller.shopee.com.br/edu/category-guide/"
        
    async def extrair_todas_categorias(self):
        """Extrai todas as 92 páginas navegando por clique"""
        print("=" * 70)
        print("SCRAPER SHOPEE - GUIA DE CATEGORIAS (CORRIGIDO)")
        print("=" * 70)
        print(f"[INFO] URL: {self.base_url}\n")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = await context.new_page()
            
            try:
                # Acessa página inicial
                await page.goto(self.base_url, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(3000)
                
                pagina_atual = 1
                max_paginas = 92
                
                while pagina_atual <= max_paginas:
                    print(f"\n[PAGINA {pagina_atual}/{max_paginas}]")
                    
                    # Extrai dados da página atual
                    dados = await self._extrair_pagina_atual(page, pagina_atual)
                    
                    if dados:
                        print(f"[OK] {len(dados)} categorias extraidas")
                        self.categorias.extend(dados)
                        
                        # Salva progresso a cada 10 páginas
                        if pagina_atual % 10 == 0:
                            self._salvar_progresso_parcial()
                    else:
                        print(f"[AVISO] Nenhum dado na pagina {pagina_atual}")
                    
                    # Tenta ir para próxima página
                    if pagina_atual < max_paginas:
                        proxima_pagina = await self._clicar_proxima_pagina(page, pagina_atual + 1)
                        if not proxima_pagina:
                            print(f"[AVISO] Nao foi possivel avancar para pagina {pagina_atual + 1}")
                            break
                    
                    pagina_atual += 1
                    await asyncio.sleep(1)
                    
            except Exception as e:
                print(f"[ERRO] {e}")
                import traceback
                traceback.print_exc()
            finally:
                await browser.close()
    
    async def _extrair_pagina_atual(self, page: Page, num_pagina: int) -> List[CategoriaShopee]:
        """Extrai dados da tabela da página atual"""
        try:
            dados = await page.evaluate("""
                () => {
                    // Encontra a tabela de dados (segunda tabela, com 16 linhas)
                    const tabelas = document.querySelectorAll('table');
                    let tabelaDados = null;
                    
                    for (const tabela of tabelas) {
                        const linhas = tabela.querySelectorAll('tr');
                        if (linhas.length > 5 && linhas.length < 25) {
                            tabelaDados = tabela;
                            break;
                        }
                    }
                    
                    if (!tabelaDados) return [];
                    
                    const resultado = [];
                    const linhas = tabelaDados.querySelectorAll('tr');
                    
                    // Pula cabeçalho (primeira linha)
                    for (let i = 1; i < linhas.length; i++) {
                        const celulas = linhas[i].querySelectorAll('td');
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
            
            categorias = []
            for d in dados:
                if d['categoria'] or d['subcategoria']:
                    cat = CategoriaShopee(
                        categoria=d['categoria'],
                        subcategoria=d['subcategoria'],
                        nivel3=d['nivel3'],
                        nivel4=d['nivel4'],
                        nivel5=d['nivel5'],
                        categoria_id=d['categoria_id'],
                        pagina=num_pagina
                    )
                    categorias.append(cat)
            
            return categorias
            
        except Exception as e:
            print(f"[ERRO] extraindo pagina {num_pagina}: {e}")
            return []
    
    async def _clicar_proxima_pagina(self, page: Page, proxima_pagina: int) -> bool:
        """Clica no botão da próxima página"""
        try:
            # Procura pelo botão de página específico
            seletores = [
                f'.ant-pagination-item-{proxima_pagina}',
                f'.ant-pagination-item[title="{proxima_pagina}"]',
                f'.ant-pagination-item:has-text("{proxima_pagina}")',
                '.ant-pagination-next',
                '[class*="pagination"] button',
                f'button:has-text("{proxima_pagina}")'
            ]
            
            for seletor in seletores:
                try:
                    botao = await page.query_selector(seletor)
                    if botao:
                        await botao.click()
                        await page.wait_for_timeout(2000)
                        return True
                except:
                    continue
            
            # Tenta via JavaScript
            sucesso = await page.evaluate(f"""
                () => {{
                    // Procura por botão com número da página
                    const botoes = document.querySelectorAll('.ant-pagination-item, [class*="pagination"] button, .pagination-item');
                    for (const botao of botoes) {{
                        const texto = botao.textContent?.trim();
                        if (texto === '{proxima_pagina}') {{
                            botao.click();
                            return true;
                        }}
                    }}
                    
                    // Tenta botão "próximo"
                    const btnNext = document.querySelector('.ant-pagination-next, .pagination-next, [class*="next"]');
                    if (btnNext && !btnNext.disabled) {{
                        btnNext.click();
                        return true;
                    }}
                    
                    return false;
                }}
            """)
            
            if sucesso:
                await page.wait_for_timeout(2000)
                return True
            
            return False
            
        except Exception as e:
            print(f"[ERRO] navegando para pagina {proxima_pagina}: {e}")
            return False
    
    def _salvar_progresso_parcial(self):
        """Salva progresso a cada 10 páginas"""
        if not self.categorias:
            return
            
        output_path = OUTPUT_DIR / "shopee_categorias_progresso.json"
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump([c.__dict__ for c in self.categorias], f, ensure_ascii=False, indent=2)
        print(f"[INFO] Progresso salvo: {len(self.categorias)} categorias")
    
    def salvar_csv_final(self, filename: str = "shopee_categorias_completo_FINAL.csv"):
        """Salva CSV final com estrutura nivelada"""
        if not self.categorias:
            print("[AVISO] Nenhuma categoria para salvar")
            return
            
        output_path = OUTPUT_DIR / filename
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL',
                'ID_CATEGORIA', 'PAGINA_ORIGEM'
            ])
            
            for cat in self.categorias:
                writer.writerow([
                    cat.categoria,
                    cat.subcategoria,
                    cat.nivel3,
                    cat.nivel4,
                    cat.nivel5,
                    cat.categoria_id,
                    cat.pagina
                ])
        
        print(f"\n[INFO] CSV final salvo: {output_path}")
        print(f"       Total: {len(self.categorias)} categorias")
    
    def gerar_resumo(self):
        """Gera resumo estatístico"""
        if not self.categorias:
            return
        
        cats_unicas = set(c.categoria for c in self.categorias if c.categoria)
        subcats_unicas = set(c.subcategoria for c in self.categorias if c.subcategoria)
        
        print("\n" + "=" * 70)
        print("RESUMO")
        print("=" * 70)
        print(f"  Total de registros:      {len(self.categorias)}")
        print(f"  Categorias unicas:       {len(cats_unicas)}")
        print(f"  Subcategorias unicas:    {len(subcats_unicas)}")
        print("=" * 70)


async def main():
    scraper = ScraperShopeeCorrigido()
    
    await scraper.extrair_todas_categorias()
    
    scraper.salvar_csv_final()
    scraper.gerar_resumo()
    
    print("\n[OK] Processo concluido!")


if __name__ == "__main__":
    asyncio.run(main())
