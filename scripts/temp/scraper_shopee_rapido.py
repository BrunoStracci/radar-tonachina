#!/usr/bin/env python3
"""
Scraper RÁPIDO do Guia de Categorias Shopee
Versão otimizada com extração direta via JavaScript
"""

import asyncio
import json
import csv
from pathlib import Path
from typing import List, Dict
from dataclasses import dataclass, asdict
from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeout

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)
PROGRESS_FILE = OUTPUT_DIR / "shopee_scraper_progress.json"


@dataclass
class CategoriaShopeeCompleta:
    categoria_id: str = ""
    categoria: str = ""
    subcategoria_id: str = ""
    subcategoria: str = ""
    nivel3_id: str = ""
    nivel3_nome: str = ""
    nivel4_id: str = ""
    nivel4_nome: str = ""
    nivel5_id: str = ""
    nivel5_nome: str = ""
    pagina: int = 0


class ScraperShopeeRapido:
    def __init__(self):
        self.categorias: List[CategoriaShopeeCompleta] = []
        self.pagina_atual = 1
        self.total_paginas = 92
        self.base_url = "https://seller.shopee.com.br/edu/category-guide/"
        
        # Carrega progresso anterior
        self._carregar_progresso()
    
    def _carregar_progresso(self):
        """Carrega progresso salvo anteriormente"""
        if PROGRESS_FILE.exists():
            try:
                with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.pagina_atual = data.get('ultima_pagina', 1)
                    print(f"[INFO] Progresso carregado. Continuando da pagina {self.pagina_atual}")
            except:
                pass
    
    def _salvar_progresso(self):
        """Salva progresso atual"""
        with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
            json.dump({'ultima_pagina': self.pagina_atual}, f)
    
    async def extrair_todas_categorias(self):
        """Extrai todas as categorias de forma rápida"""
        print("=" * 70)
        print("SCRAPER SHOPEE - VERSAO RAPIDA")
        print("=" * 70)
        print(f"[INFO] URL: {self.base_url}")
        print(f"[INFO] Total de paginas: {self.total_paginas}")
        print(f"[INFO] Comecando da pagina: {self.pagina_atual}\n")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = await context.new_page()
            
            try:
                for pagina_num in range(self.pagina_atual, self.total_paginas + 1):
                    print(f"\n[PAGINA {pagina_num}/{self.total_paginas}]")
                    
                    sucesso = await self._extrair_pagina(page, pagina_num)
                    
                    if sucesso:
                        self.pagina_atual = pagina_num + 1
                        self._salvar_progresso()
                        # Salva dados parciais
                        self._salvar_dados_parciais()
                    else:
                        print(f"[AVISO] Falha na pagina {pagina_num}, pulando...")
                    
                    # Pausa curta entre paginas
                    await asyncio.sleep(1)
                    
            except Exception as e:
                print(f"[ERRO] {e}")
            finally:
                await browser.close()
                self._salvar_progresso()
    
    async def _extrair_pagina(self, page: Page, pagina_num: int) -> bool:
        """Extrai dados de uma página específica"""
        try:
            # Navega para página com timeout curto
            url = f"{self.base_url}?page={pagina_num}"
            
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            except PlaywrightTimeout:
                print(f"[AVISO] Timeout navegando para pagina {pagina_num}")
                return False
            
            # Aguarda carregamento rápido
            await page.wait_for_timeout(2000)
            
            # Extrai dados via JavaScript (mais rápido que query_selector)
            dados = await page.evaluate("""
                () => {
                    const resultado = [];
                    
                    // Procura por tabelas
                    const tabelas = document.querySelectorAll('table');
                    
                    for (const tabela of tabelas) {
                        const linhas = tabela.querySelectorAll('tr');
                        
                        for (let i = 1; i < linhas.length; i++) {
                            const celulas = linhas[i].querySelectorAll('td');
                            if (celulas.length >= 2) {
                                const rowData = {
                                    categoria_id: celulas[0]?.textContent?.trim() || '',
                                    categoria: celulas[1]?.textContent?.trim() || '',
                                    subcategoria: celulas[2]?.textContent?.trim() || '',
                                    nivel3: celulas[3]?.textContent?.trim() || '',
                                    nivel4: celulas[4]?.textContent?.trim() || '',
                                    nivel5: celulas[5]?.textContent?.trim() || ''
                                };
                                
                                // Se não tem categoria, tenta extrair de links
                                if (!rowData.categoria) {
                                    const links = linhas[i].querySelectorAll('a');
                                    for (const link of links) {
                                        const texto = link.textContent?.trim();
                                        const href = link.getAttribute('href');
                                        if (texto) {
                                            rowData.categoria = texto;
                                            // Tenta extrair ID da URL
                                            if (href) {
                                                const match = href.match(/catid[=/-](\d+)/);
                                                if (match) rowData.categoria_id = match[1];
                                            }
                                            break;
                                        }
                                    }
                                }
                                
                                if (rowData.categoria) {
                                    resultado.push(rowData);
                                }
                            }
                        }
                    }
                    
                    // Se não achou tabela, procura por divs de categoria
                    if (resultado.length === 0) {
                        const divs = document.querySelectorAll('[class*="category"], [class*="categoria"]');
                        for (const div of divs) {
                            const texto = div.textContent?.trim();
                            if (texto && texto.length > 0 && texto.length < 100) {
                                resultado.push({
                                    categoria_id: div.getAttribute('data-id') || '',
                                    categoria: texto,
                                    subcategoria: '',
                                    nivel3: '',
                                    nivel4: '',
                                    nivel5: ''
                                });
                            }
                        }
                    }
                    
                    return resultado;
                }
            """)
            
            if dados and len(dados) > 0:
                print(f"[OK] {len(dados)} categorias extraidas")
                
                # Adiciona à lista principal
                for d in dados[:5]:  # Limita para não lotar
                    cat = CategoriaShopeeCompleta(
                        categoria_id=str(d.get('categoria_id', '')).replace('\n', ' ').strip(),
                        categoria=str(d.get('categoria', '')).replace('\n', ' ').strip()[:100],
                        subcategoria=str(d.get('subcategoria', '')).replace('\n', ' ').strip()[:100],
                        nivel3_nome=str(d.get('nivel3', '')).replace('\n', ' ').strip()[:100],
                        nivel4_nome=str(d.get('nivel4', '')).replace('\n', ' ').strip()[:100],
                        nivel5_nome=str(d.get('nivel5', '')).replace('\n', ' ').strip()[:100],
                        pagina=pagina_num
                    )
                    self.categorias.append(cat)
                
                return True
            else:
                print(f"[AVISO] Nenhuma categoria encontrada na pagina {pagina_num}")
                return False
                
        except Exception as e:
            print(f"[ERRO] Pagina {pagina_num}: {e}")
            return False
    
    def _salvar_dados_parciais(self):
        """Salva dados parciais para não perder progresso"""
        if not self.categorias:
            return
            
        output_path = OUTPUT_DIR / "shopee_categorias_parcial.json"
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump([c.__dict__ for c in self.categorias], f, ensure_ascii=False, indent=2)
    
    def salvar_csv_final(self, filename: str = "shopee_categorias_guia_completo.csv"):
        """Salva CSV final"""
        if not self.categorias:
            print("[AVISO] Nenhuma categoria para salvar")
            return
            
        output_path = OUTPUT_DIR / filename
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'CATEGORIA_ID', 'CATEGORIA',
                'SUBCATEGORIA_ID', 'SUBCATEGORIA',
                'NIVEL3_ID', 'NIVEL3_NOME',
                'NIVEL4_ID', 'NIVEL4_NOME',
                'NIVEL5_ID', 'NIVEL5_NOME',
                'PAGINA_ORIGEM'
            ])
            
            for cat in self.categorias:
                writer.writerow([
                    cat.categoria_id, cat.categoria,
                    cat.subcategoria_id, cat.subcategoria,
                    cat.nivel3_id, cat.nivel3_nome,
                    cat.nivel4_id, cat.nivel4_nome,
                    cat.nivel5_id, cat.nivel5_nome,
                    cat.pagina
                ])
        
        print(f"\n[INFO] CSV final salvo: {output_path}")
        print(f"       Total de registros: {len(self.categorias)}")
    
    def gerar_resumo(self):
        """Gera resumo"""
        if not self.categorias:
            return
        
        print("\n" + "=" * 70)
        print("RESUMO")
        print("=" * 70)
        print(f"  Total de registros: {len(self.categorias)}")
        print(f"  Paginas processadas: {self.pagina_atual - 1}/{self.total_paginas}")
        print("=" * 70)


async def main():
    scraper = ScraperShopeeRapido()
    
    # Extrai categorias
    await scraper.extrair_todas_categorias()
    
    # Salva resultados
    scraper.salvar_csv_final()
    scraper.gerar_resumo()
    
    print("\n[OK] Processo concluido!")


if __name__ == "__main__":
    asyncio.run(main())
