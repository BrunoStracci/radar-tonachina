#!/usr/bin/env python3
"""
Scraper COMPLETO do Guia de Categorias Shopee
Extrai todas as 92 páginas com hierarquia: Categoria > Sub > 3º > 4º > 5º nível + IDs
URL: https://seller.shopee.com.br/edu/category-guide/
"""

import asyncio
import json
import csv
import re
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from playwright.async_api import async_playwright, Page
from urllib.parse import urljoin, urlparse, parse_qs

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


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
    
    def to_dict(self):
        return asdict(self)


class ScraperCategoriasShopee:
    def __init__(self):
        self.categorias: List[CategoriaShopeeCompleta] = []
        self.categorias_unicas: Dict[str, Dict] = {}  # Para evitar duplicados
        self.base_url = "https://seller.shopee.com.br/edu/category-guide/"
        self.total_paginas = 92
        
    async def extrair_todas_categorias(self):
        """Extrai todas as categorias de todas as páginas"""
        print("=" * 70)
        print("SCRAPER DE CATEGORIAS SHOPEE - GUIA DO VENDEDOR")
        print("=" * 70)
        print(f"\n[INFO] Acessando: {self.base_url}")
        print(f"[INFO] Total de páginas: {self.total_paginas}\n")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = await context.new_page()
            
            try:
                # Acessa página inicial
                await page.goto(self.base_url, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(3000)
                
                # Aguarda carregamento do conteúdo
                await self._aguardar_carregamento(page)
                
                # Extrai de todas as páginas
                for pagina_num in range(1, self.total_paginas + 1):
                    print(f"\n{'='*70}")
                    print(f"[PAGINA {pagina_num}/{self.total_paginas}]")
                    print(f"{'='*70}")
                    
                    # Navega para a página (se não for a primeira)
                    if pagina_num > 1:
                        sucesso = await self._navegar_pagina(page, pagina_num)
                        if not sucesso:
                            print(f"[AVISO] Nao foi possivel acessar pagina {pagina_num}")
                            continue
                    
                    # Extrai categorias da página atual
                    await self._extrair_categorias_pagina(page, pagina_num)
                    
                    # Pausa entre páginas para não sobrecarregar
                    await asyncio.sleep(2)
                
            except Exception as e:
                print(f"[ERRO] Falha durante scraping: {e}")
                import traceback
                traceback.print_exc()
            finally:
                await browser.close()
    
    async def _aguardar_carregamento(self, page: Page):
        """Aguarda carregamento completo da página"""
        print("[INFO] Aguardando carregamento da página...")
        
        # Tenta encontrar elementos de categoria
        for _ in range(10):
            seletores = [
                '[class*="category"]',
                '[class*="tree"]',
                '.category-item',
                '.tree-node',
                '[data-testid*="category"]',
                'table tr',
                '.ant-table-row',
                '.shopee-table-row'
            ]
            
            for seletor in seletores:
                try:
                    elementos = await page.query_selector_all(seletor)
                    if len(elementos) > 0:
                        print(f"[OK] Pagina carregada. {len(elementos)} elementos encontrados")
                        return
                except:
                    continue
            
            await page.wait_for_timeout(1000)
        
        print("[AVISO] Timeout aguardando carregamento")
    
    async def _navegar_pagina(self, page: Page, pagina_num: int) -> bool:
        """Navega para uma página específica"""
        try:
            # Procura por paginação
            seletores_paginacao = [
                f'.ant-pagination-item-{pagina_num}',
                f'.pagination-item:nth-child({pagina_num})',
                f'[data-page="{pagina_num}"]',
                f'a[href*="page={pagina_num}"]',
                '.ant-pagination-next',
                '.next-page',
                '.pagination-next'
            ]
            
            for seletor in seletores_paginacao:
                try:
                    botao = await page.query_selector(seletor)
                    if botao:
                        await botao.click()
                        await page.wait_for_timeout(3000)
                        await self._aguardar_carregamento(page)
                        return True
                except:
                    continue
            
            # Tenta via URL
            url_pagina = f"{self.base_url}?page={pagina_num}"
            await page.goto(url_pagina, wait_until="networkidle")
            await page.wait_for_timeout(3000)
            return True
            
        except Exception as e:
            print(f"[ERRO] Falha navegando pagina {pagina_num}: {e}")
            return False
    
    async def _extrair_categorias_pagina(self, page: Page, pagina_num: int):
        """Extrai categorias de uma página específica"""
        
        # Procura por tabelas ou listas de categorias
        estrutura = await self._analisar_estrutura_pagina(page)
        
        if estrutura == "tabela":
            await self._extrair_de_tabela(page, pagina_num)
        elif estrutura == "arvore":
            await self._extrair_de_arvore(page, pagina_num)
        elif estrutura == "lista":
            await self._extrair_de_lista(page, pagina_num)
        else:
            print(f"[AVISO] Estrutura nao reconhecida na pagina {pagina_num}")
    
    async def _analisar_estrutura_pagina(self, page: Page) -> str:
        """Analisa qual estrutura a página usa"""
        
        # Verifica se tem tabela
        tabela = await page.query_selector('table, .ant-table, .data-table')
        if tabela:
            return "tabela"
        
        # Verifica se tem árvore
        arvore = await page.query_selector('.tree-view, .category-tree, [class*="tree"]')
        if arvore:
            return "arvore"
        
        # Verifica se tem lista
        lista = await page.query_selector('.category-list, .list-view, ul li')
        if lista:
            return "lista"
        
        return "desconhecida"
    
    async def _extrair_de_tabela(self, page: Page, pagina_num: int):
        """Extrai dados de uma tabela HTML"""
        print(f"[INFO] Extraindo de tabela...")
        
        try:
            # Pega todas as linhas da tabela
            linhas = await page.query_selector_all('table tr, .ant-table-row, .table-row')
            
            print(f"[OK] {len(linhas)} linhas encontradas")
            
            for i, linha in enumerate(linhas[1:], 1):  # Pula cabeçalho
                try:
                    dados = await self._extrair_linha_tabela(linha)
                    if dados:
                        self._adicionar_categoria(dados, pagina_num)
                        
                        if i <= 5:  # Mostra primeiras 5
                            print(f"  [{i}] {dados['categoria'][:40]}...")
                        
                except Exception as e:
                    continue
                    
        except Exception as e:
            print(f"[ERRO] Falha extraindo tabela: {e}")
    
    async def _extrair_linha_tabela(self, linha) -> Optional[Dict]:
        """Extrai dados de uma linha de tabela"""
        celulas = await linha.query_selector_all('td, .ant-table-cell')
        
        if len(celulas) < 2:
            return None
        
        # Extrai texto de cada célula
        valores = []
        for celula in celulas:
            texto = await celula.inner_text()
            valores.append(texto.strip())
        
        # Tenta identificar colunas
        # Assumindo: ID | Categoria | Sub | 3º | 4º | 5º | ...
        
        resultado = {
            'categoria_id': valores[0] if len(valores) > 0 else '',
            'categoria': valores[1] if len(valores) > 1 else '',
            'subcategoria': valores[2] if len(valores) > 2 else '',
            'nivel3': valores[3] if len(valores) > 3 else '',
            'nivel4': valores[4] if len(valores) > 4 else '',
            'nivel5': valores[5] if len(valores) > 5 else ''
        }
        
        # Se não tem categoria principal, tenta extrair de links
        if not resultado['categoria']:
            links = await linha.query_selector_all('a')
            for link in links:
                texto = await link.inner_text()
                href = await link.get_attribute('href')
                
                if texto and not resultado['categoria']:
                    resultado['categoria'] = texto
                    # Tenta extrair ID da URL
                    if href:
                        match = re.search(r'catid[=/-](\d+)', href)
                        if match:
                            resultado['categoria_id'] = match.group(1)
        
        return resultado if resultado['categoria'] else None
    
    async def _extrair_de_arvore(self, page: Page, pagina_num: int):
        """Extrai dados de uma estrutura em árvore"""
        print(f"[INFO] Extraindo de estrutura em arvore...")
        
        try:
            # Expande todos os nós da árvore
            botoes_expandir = await page.query_selector_all(
                '.tree-node-collapsed, .expand-icon, [class*="expand"], .ant-tree-switcher'
            )
            
            for botao in botoes_expandir[:20]:  # Limita para não travar
                try:
                    await botao.click()
                    await page.wait_for_timeout(500)
                except:
                    continue
            
            # Extrai todos os nós
            nos = await page.query_selector_all(
                '.tree-node, .ant-tree-node, [class*="tree-node"], .category-node'
            )
            
            print(f"[OK] {len(nos)} nos encontrados")
            
            for no in nos:
                await self._processar_no_arvore(no, [], pagina_num)
                
        except Exception as e:
            print(f"[ERRO] Falha extraindo arvore: {e}")
    
    async def _processar_no_arvore(self, no, hierarquia_pai, pagina_num):
        """Processa um nó da árvore recursivamente"""
        try:
            # Extrai informações do nó
            texto = await no.inner_text()
            
            # Tenta encontrar ID
            data_id = await no.get_attribute('data-id')
            data_key = await no.get_attribute('data-key')
            
            cat_id = data_id or data_key or ''
            
            # Determina nível pela profundidade
            nivel = len(hierarquia_pai)
            
            # Cria hierarquia atual
            hierarquia = hierarquia_pai + [{'nome': texto, 'id': cat_id, 'nivel': nivel}]
            
            # Se é folha (sem filhos), salva
            filhos = await no.query_selector_all(':scope > .tree-children > .tree-node')
            if not filhos:
                self._salvar_hierarquia(hierarquia, pagina_num)
            else:
                # Processa filhos
                for filho in filhos:
                    await self._processar_no_arvore(filho, hierarquia, pagina_num)
                    
        except Exception as e:
            pass
    
    async def _extrair_de_lista(self, page: Page, pagina_num: int):
        """Extrai dados de uma lista de categorias"""
        print(f"[INFO] Extraindo de lista...")
        
        try:
            itens = await page.query_selector_all('.category-item, .list-item, li')
            
            print(f"[OK] {len(itens)} itens encontrados")
            
            for item in itens:
                try:
                    nome = await item.inner_text()
                    
                    # Tenta extrair ID
                    data_id = await item.get_attribute('data-id')
                    href = await item.get_attribute('href')
                    
                    cat_id = data_id or ''
                    if href and not cat_id:
                        match = re.search(r'catid[=/-](\d+)', href)
                        if match:
                            cat_id = match.group(1)
                    
                    if nome:
                        self._adicionar_categoria({
                            'categoria_id': cat_id,
                            'categoria': nome,
                            'subcategoria': '',
                            'nivel3': '',
                            'nivel4': '',
                            'nivel5': ''
                        }, pagina_num)
                        
                except:
                    continue
                    
        except Exception as e:
            print(f"[ERRO] Falha extraindo lista: {e}")
    
    def _adicionar_categoria(self, dados: Dict, pagina_num: int):
        """Adiciona categoria à lista, evitando duplicados"""
        
        # Cria chave única
        chave = f"{dados.get('categoria', '')}|{dados.get('subcategoria', '')}|{dados.get('nivel3', '')}"
        
        if chave in self.categorias_unicas:
            return
        
        cat = CategoriaShopeeCompleta(
            categoria_id=dados.get('categoria_id', ''),
            categoria=dados.get('categoria', ''),
            subcategoria_id='',  # Pode extrair depois se necessário
            subcategoria=dados.get('subcategoria', ''),
            nivel3_id='',
            nivel3_nome=dados.get('nivel3', ''),
            nivel4_id='',
            nivel4_nome=dados.get('nivel4', ''),
            nivel5_id='',
            nivel5_nome=dados.get('nivel5', ''),
            pagina=pagina_num
        )
        
        self.categorias.append(cat)
        self.categorias_unicas[chave] = dados
    
    def _salvar_hierarquia(self, hierarquia: List[Dict], pagina_num: int):
        """Salva uma hierarquia completa"""
        cat = CategoriaShopeeCompleta(pagina=pagina_num)
        
        for item in hierarquia:
            nivel = item['nivel']
            nome = item['nome']
            cat_id = item.get('id', '')
            
            if nivel == 0:
                cat.categoria = nome
                cat.categoria_id = cat_id
            elif nivel == 1:
                cat.subcategoria = nome
                cat.subcategoria_id = cat_id
            elif nivel == 2:
                cat.nivel3_nome = nome
                cat.nivel3_id = cat_id
            elif nivel == 3:
                cat.nivel4_nome = nome
                cat.nivel4_id = cat_id
            elif nivel == 4:
                cat.nivel5_nome = nome
                cat.nivel5_id = cat_id
        
        self.categorias.append(cat)
    
    def salvar_csv_nivelado(self, filename: str = "shopee_categorias_guia_completo.csv"):
        """Salva CSV com estrutura nivelada"""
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
        
        print(f"\n[INFO] CSV nivelado salvo: {output_path}")
        print(f"       Total de registros: {len(self.categorias)}")
    
    def gerar_resumo(self):
        """Gera resumo da coleta"""
        if not self.categorias:
            print("[AVISO] Nenhuma categoria coletada")
            return
        
        print("\n" + "=" * 70)
        print("RESUMO DA COLETA")
        print("=" * 70)
        
        # Conta por nível
        cats_raiz = set()
        subcats = set()
        nivel3 = set()
        nivel4 = set()
        nivel5 = set()
        
        for cat in self.categorias:
            if cat.categoria:
                cats_raiz.add(cat.categoria)
            if cat.subcategoria:
                subcats.add(cat.subcategoria)
            if cat.nivel3_nome:
                nivel3.add(cat.nivel3_nome)
            if cat.nivel4_nome:
                nivel4.add(cat.nivel4_nome)
            if cat.nivel5_nome:
                nivel5.add(cat.nivel5_nome)
        
        print(f"  Categorias raiz:       {len(cats_raiz)}")
        print(f"  Subcategorias:         {len(subcats)}")
        print(f"  3o nivel:              {len(nivel3)}")
        print(f"  4o nivel:              {len(nivel4)}")
        print(f"  5o nivel:              {len(nivel5)}")
        print(f"  Total de registros:    {len(self.categorias)}")
        print(f"  Paginas processadas:   {self.total_paginas}")
        print("=" * 70)


async def main():
    scraper = ScraperCategoriasShopee()
    
    # Extrai categorias
    await scraper.extrair_todas_categorias()
    
    if scraper.categorias:
        # Salva resultados
        scraper.salvar_csv_nivelado()
        scraper.gerar_resumo()
        
        print("\n[OK] Scraping concluido com sucesso!")
        print(f"[INFO] Arquivos salvos em: {OUTPUT_DIR.absolute()}")
    else:
        print("\n[ERRO] Nenhuma categoria foi coletada")
        print("[INFO] O site pode estar bloqueando scraping automatizado")


if __name__ == "__main__":
    asyncio.run(main())
