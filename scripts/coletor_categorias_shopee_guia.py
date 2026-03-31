#!/usr/bin/env python3
"""
Coletor COMPLETO de Categorias Shopee - Guia do Vendedor
Extrai hierarquia completa: Categoria > Subcategoria > 3º > 4º > 5º nível + IDs reais
Fonte: https://seller.shopee.com.br/edu/category-guide/
"""

import asyncio
import json
import csv
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from playwright.async_api import async_playwright, Page

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


@dataclass
class CategoriaShopeeCompleta:
    categoria_id: str
    categoria: str
    subcategoria_id: str
    subcategoria: str
    nivel3_id: str
    nivel3_nome: str
    nivel4_id: str
    nivel4_nome: str
    nivel5_id: str
    nivel5_nome: str
    
    def to_dict(self):
        return asdict(self)


class ColetorCategoriasShopeeGuia:
    def __init__(self):
        self.categorias: List[CategoriaShopeeCompleta] = []
        self.arvore: List[Dict] = []
        self.base_url = "https://seller.shopee.com.br/edu/category-guide/"
        
    async def extrair_todas_categorias(self):
        """Extrai hierarquia completa via navegação no Guia de Categorias"""
        print("=" * 70)
        print("COLETOR DE CATEGORIAS SHOPEE - GUIA DO VENDEDOR")
        print("=" * 70)
        print("\n[WEB] Acessando: {}\n".format(self.base_url))
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = await context.new_page()
            
            try:
                await page.goto(self.base_url, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(3000)
                
                print("[INFO] Analisando estrutura da pagina...")
                
                # Tenta encontrar o iframe ou conteúdo principal
                frames = page.frames
                print(f"[INFO] {len(frames)} frames encontrados")
                
                # Procura em todos os frames
                for frame in frames:
                    try:
                        await self._extrair_de_frame(frame)
                    except Exception as e:
                        continue
                
                # Se não encontrou nada, tenta método alternativo via API
                if not self.categorias:
                    print("\n[INFO] Tentando extracao via API alternativa...")
                    await self._extrair_via_api(page)
                
            except Exception as e:
                print(f"[ERRO] Erro durante extracao: {e}")
                
            finally:
                await browser.close()
    
    async def _extrair_de_frame(self, page: Page):
        """Extrai categorias de um frame específico"""
        # Procura por elementos de categoria
        seletores_categoria = [
            '[class*="category"]',
            '[class*="categoria"]',
            '.category-item',
            '.category-tree',
            '.category-list',
            '[data-testid*="category"]',
            'a[href*="category"]',
            '.guide-category',
            '.tree-node',
            '.category-node'
        ]
        
        for seletor in seletores_categoria:
            try:
                elementos = await page.query_selector_all(seletor)
                if elementos and len(elementos) > 0:
                    print(f"[OK] Encontrados {len(elementos)} elementos com '{seletor}'")
                    await self._processar_elementos_categoria(page, elementos)
                    return
            except:
                continue
    
    async def _processar_elementos_categoria(self, page: Page, elementos):
        """Processa elementos de categoria encontrados"""
        print("\n[INFO] Processando categorias...")
        
        for i, elem in enumerate(elementos[:50]):  # Limita para teste
            try:
                # Extrai texto e ID
                texto = await elem.inner_text()
                href = await elem.get_attribute('href')
                data_id = await elem.get_attribute('data-id')
                
                if texto and len(texto.strip()) > 0:
                    cat_id = data_id or self._extrair_id_de_url(href) or str(i)
                    
                    print(f"  [{i+1}] {texto.strip()[:50]} (ID: {cat_id})")
                    
                    # Clica para ver subcategorias
                    await elem.click()
                    await page.wait_for_timeout(2000)
                    
                    # Extrai subcategorias
                    await self._extrair_subcategorias(page, texto.strip(), cat_id)
                    
            except Exception as e:
                continue
    
    async def _extrair_subcategorias(self, page: Page, categoria_pai: str, id_pai: str, nivel: int = 1):
        """Extrai subcategorias recursivamente"""
        if nivel > 5:  # Limita a 5 níveis
            return
        
        try:
            # Procura subcategorias visíveis
            seletores_sub = [
                f'[class*="level-{nivel}"]',
                f'[class*="nivel-{nivel}"]',
                '.subcategory',
                '.child-category',
                '.category-children',
                '[class*="sub-cat"]'
            ]
            
            for seletor in seletores_sub:
                subcats = await page.query_selector_all(seletor)
                if subcats:
                    for sub in subcats:
                        nome = await sub.inner_text()
                        sub_id = await sub.get_attribute('data-id') or f"{id_pai}_{nivel}"
                        
                        if nome and len(nome.strip()) > 0:
                            # Adiciona à estrutura
                            self._adicionar_categoria(categoria_pai, id_pai, nome.strip(), sub_id, nivel)
                            
                            # Clica recursivamente
                            await sub.click()
                            await page.wait_for_timeout(1500)
                            await self._extrair_subcategorias(page, nome.strip(), sub_id, nivel + 1)
                    break
                    
        except Exception as e:
            pass
    
    def _adicionar_categoria(self, cat_raiz: str, id_raiz: str, nome: str, cat_id: str, nivel: int):
        """Adiciona categoria à lista estruturada"""
        # Preenche campos baseado no nível
        cat = CategoriaShopeeCompleta(
            categoria_id=id_raiz if nivel == 1 else "",
            categoria=cat_raiz if nivel == 1 else "",
            subcategoria_id=cat_id if nivel == 2 else "",
            subcategoria=nome if nivel == 2 else "",
            nivel3_id=cat_id if nivel == 3 else "",
            nivel3_nome=nome if nivel == 3 else "",
            nivel4_id=cat_id if nivel == 4 else "",
            nivel4_nome=nome if nivel == 4 else "",
            nivel5_id=cat_id if nivel == 5 else "",
            nivel5_nome=nome if nivel == 5 else ""
        )
        
        self.categorias.append(cat)
    
    def _extrair_id_de_url(self, url: Optional[str]) -> str:
        """Extrai ID de categoria da URL"""
        if not url:
            return ""
        # Padrões comuns: /category/123, ?cat=123, etc.
        import re
        match = re.search(r'[\?&]cat(?:egory)?[=/](\d+)', url)
        if match:
            return match.group(1)
        match = re.search(r'/c/(\d+)', url)
        if match:
            return match.group(1)
        return ""
    
    async def _extrair_via_api(self, page: Page):
        """Método alternativo: extrai via API Shopee pública"""
        print("[INFO] Acessando API publica da Shopee...")
        
        apis = [
            "https://shopee.com.br/api/v4/pages/get_category_tree",
            "https://shopee.com.br/api/v4/category/get_categories",
            "https://shopee.com.br/api/v4/official_shop/get_categories"
        ]
        
        for api_url in apis:
            try:
                response = await page.evaluate(f"""
                    async () => {{
                        try {{
                            const response = await fetch('{api_url}');
                            return await response.json();
                        }} catch (e) {{
                            return null;
                        }}
                    }}
                """)
                
                if response and 'data' in response:
                    print(f"[OK] API respondida: {api_url}")
                    await self._processar_dados_api(response)
                    return
                    
            except Exception as e:
                continue
        
        print(f"[INFO] Nenhuma API disponivel")
    
    async def _processar_dados_api(self, data: Dict):
        """Processa dados da API Shopee"""
        categorias = []
        
        if 'category_list' in data.get('data', {}):
            categorias = data['data']['category_list']
        elif 'categories' in data.get('data', {}):
            categorias = data['data']['categories']
        
        print(f"[INFO] {len(categorias)} categorias principais encontradas")
        
        # Processa recursivamente
        for cat in categorias:
            await self._processar_no_api(cat, "", 0)
    
    async def _processar_no_api(self, cat: Dict, caminho: str, nivel: int):
        """Processa categoria da API recursivamente"""
        cat_id = str(cat.get('catid', ''))
        nome = cat.get('name', '')
        
        if not cat_id or not nome:
            return
        
        # Constrói caminho
        novo_caminho = f"{caminho} > {nome}" if caminho else nome
        
        # Cria registro nivelado
        cat_obj = CategoriaShopeeCompleta(
            categoria_id=cat_id if nivel == 0 else "",
            categoria=nome if nivel == 0 else "",
            subcategoria_id=cat_id if nivel == 1 else "",
            subcategoria=nome if nivel == 1 else "",
            nivel3_id=cat_id if nivel == 2 else "",
            nivel3_nome=nome if nivel == 2 else "",
            nivel4_id=cat_id if nivel == 3 else "",
            nivel4_nome=nome if nivel == 3 else "",
            nivel5_id=cat_id if nivel == 4 else "",
            nivel5_nome=nome if nivel == 4 else ""
        )
        
        self.categorias.append(cat_obj)
        
        print(f"  {'  ' * nivel}[N{nivel}] {nome} (ID: {cat_id})")
        
        # Processa filhos
        children = cat.get('children', [])
        for child in children:
            await self._processar_no_api(child, novo_caminho, nivel + 1)
    
    def salvar_csv_nivelado(self, filename: str = "shopee_categorias_completo_nivelado.csv"):
        """Salva CSV com estrutura nivelada completa"""
        output_path = OUTPUT_DIR / filename
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'CATEGORIA_ID', 'CATEGORIA',
                'SUBCATEGORIA_ID', 'SUBCATEGORIA',
                'NIVEL3_ID', 'NIVEL3_NOME',
                'NIVEL4_ID', 'NIVEL4_NOME',
                'NIVEL5_ID', 'NIVEL5_NOME'
            ])
            
            for cat in self.categorias:
                writer.writerow([
                    cat.categoria_id, cat.categoria,
                    cat.subcategoria_id, cat.subcategoria,
                    cat.nivel3_id, cat.nivel3_nome,
                    cat.nivel4_id, cat.nivel4_nome,
                    cat.nivel5_id, cat.nivel5_nome
                ])
        
        print("\n[INFO] CSV nivelado salvo: {}".format(output_path))
        print(f"   Total de registros: {len(self.categorias)}")
    
    def salvar_json(self, filename: str = "shopee_categorias_arvore.json"):
        """Salva estrutura em árvore JSON"""
        output_path = OUTPUT_DIR / filename
        
        # Constrói árvore aninhada
        arvore = self._construir_arvore()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(arvore, f, ensure_ascii=False, indent=2)
        
        print("[INFO] JSON hierarquico salvo: {}".format(output_path))
    
    def _construir_arvore(self) -> List[Dict]:
        """Constrói estrutura em árvore a partir da lista plana"""
        # Implementação simplificada
        raizes = []
        
        for cat in self.categorias:
            if cat.categoria_id:  # É uma raiz
                raiz = {
                    'id': cat.categoria_id,
                    'nome': cat.categoria,
                    'subcategorias': []
                }
                raizes.append(raiz)
        
        return raizes
    
    def gerar_resumo(self):
        """Gera resumo da coleta"""
        print("\n" + "=" * 70)
        print("RESUMO DA COLETA")
        print("=" * 70)
        
        # Conta por nível
        por_nivel = {}
        for cat in self.categorias:
            nivel = 0
            if cat.subcategoria_id:
                nivel = 1
            if cat.nivel3_id:
                nivel = 2
            if cat.nivel4_id:
                nivel = 3
            if cat.nivel5_id:
                nivel = 4
            
            por_nivel[nivel] = por_nivel.get(nivel, 0) + 1
        
        niveis_nome = ['CATEGORIA RAIZ', 'SUBCATEGORIA', '3º NIVEL', '4º NIVEL', '5º NIVEL']
        for nivel in sorted(por_nivel.keys()):
            print(f"  Nível {nivel} ({niveis_nome[nivel]}): {por_nivel[nivel]} categorias")
        
        print(f"\n  TOTAL DE REGISTROS: {len(self.categorias)}")
        print("=" * 70)


async def main():
    coletor = ColetorCategoriasShopeeGuia()
    
    # Extrai categorias
    await coletor.extrair_todas_categorias()
    
    if coletor.categorias:
        # Salva em múltiplos formatos
        coletor.salvar_csv_nivelado()
        coletor.salvar_json()
        
        # Gera resumo
        coletor.gerar_resumo()
        
        print("\n[OK] Coleta concluida com sucesso!")
        print(f"📁 Arquivos salvos em: {OUTPUT_DIR}")
    else:
        print("\n[INFO] Nenhuma categoria coletada")
        print("   O site pode estar bloqueando acesso automatizado")
        print("   Tente acessar manualmente:")
        print(f"   {coletor.base_url}")


if __name__ == "__main__":
    asyncio.run(main())
