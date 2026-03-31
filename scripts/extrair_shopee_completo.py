#!/usr/bin/env python3
"""
Extrator COMPLETO de categorias Shopee via navegação recursiva
Extrai TODA a hierarquia, não apenas categorias principais
"""
import asyncio
import json
from playwright.async_api import async_playwright
from pathlib import Path
from collections import defaultdict

BASE_URL = "https://shopee.com.br"
OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)

class ExtratorShopeeCompleto:
    def __init__(self):
        self.categorias = {}
        self.contador = defaultdict(int)
        
    async def extrair(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()
            
            print("🌐 Acessando Shopee...")
            await page.goto(BASE_URL, wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(5000)
            
            print("🔍 Procurando menu de categorias...")
            
            # Tentar encontrar e clicar no menu de categorias
            try:
                # Seletores comuns para menu de categorias
                seletores_menu = [
                    'text=Categorias',
                    '[data-testid="category-menu"]',
                    '.shopee-category-list',
                    'a[href*="category"]',
                    '.header-category-list',
                ]
                
                for seletor in seletores_menu:
                    try:
                        await page.click(seletor, timeout=3000)
                        print(f"✅ Menu encontrado: {seletor}")
                        await page.wait_for_timeout(3000)
                        break
                    except:
                        continue
            except:
                print("⚠️  Menu não encontrado, tentando extração direta...")
            
            # Extrair categorias principais da página
            print("📂 Extraindo categorias principais...")
            cats_principais = await self._extrair_categorias_pagina(page)
            
            print(f"📊 Encontradas {len(cats_principais)} categorias principais")
            
            # Para cada categoria, navegar e extrair subcategorias recursivamente
            estrutura = []
            for i, cat in enumerate(cats_principais[:35]):  # Primeiras 35
                print(f"\n🔎 [{i+1}/{len(cats_principais)}] Explorando: {cat['nome']}")
                
                arvore = await self._explorar_categoria_recursivo(page, cat, nivel=0)
                if arvore:
                    estrutura.append(arvore)
                    self.contador['total'] += 1
                    
                    # Contar subcategorias
                    if 'subcategorias' in arvore:
                        self.contador['nivel_1'] += len(arvore['subcategorias'])
                        for sub in arvore['subcategorias']:
                            self.contador['total'] += 1
                            if 'subcategorias' in sub:
                                self.contador['nivel_2'] += len(sub['subcategorias'])
                                self.contador['total'] += len(sub['subcategorias'])
            
            await browser.close()
            
            # Salvar resultados
            self._salvar_resultados(estrutura)
            
            return estrutura
    
    async def _extrair_categorias_pagina(self, page):
        """Extrai categorias principais da página atual"""
        categorias = []
        
        seletores = [
            '.category-list a',
            '.shopee-category-item',
            '[data-testid*="category"]',
            'a[href*="/cat."]',
            '.header-category-item',
            '.home-category-list__category',
        ]
        
        for seletor in seletores:
            try:
                elementos = await page.query_selector_all(seletor)
                
                for elem in elementos[:50]:
                    try:
                        href = await elem.get_attribute('href')
                        nome = await elem.inner_text()
                        
                        if href and nome and len(nome.strip()) > 1:
                            cat_id = self._extrair_id(href)
                            if cat_id and not any(c['id'] == cat_id for c in categorias):
                                categorias.append({
                                    'id': cat_id,
                                    'nome': nome.strip()[:100],
                                    'url': href if href.startswith('http') else f"{BASE_URL}{href}"
                                })
                    except:
                        continue
                
                if len(categorias) > 10:
                    break
                    
            except:
                continue
        
        # Se não encontrou nada, usar lista padrão conhecida
        if len(categorias) == 0:
            print("⚠️  Usando lista de categorias conhecidas...")
            return self._categorias_padrao()
        
        return categorias
    
    async def _explorar_categoria_recursivo(self, page, cat_info, nivel=0, max_nivel=3):
        """Explora categoria e suas subcategorias recursivamente"""
        if nivel > max_nivel:
            return None
        
        try:
            # Navegar para URL da categoria
            await page.goto(cat_info['url'], wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(3000)
            
            resultado = {
                'id': cat_info['id'],
                'nome': cat_info['nome'],
                'url': cat_info['url'],
                'nivel': nivel,
                'subcategorias': []
            }
            
            # Extrair subcategorias desta página
            subcats = await self._extrair_subcategorias_pagina(page, cat_info['id'])
            
            print(f"   {'  ' * nivel}📁 Nível {nivel}: {len(subcats)} subcategorias")
            
            # Recursão para cada subcategoria
            for sub in subcats[:20]:  # Limitar para não sobrecarregar
                sub_arvore = await self._explorar_categoria_recursivo(
                    page, sub, nivel + 1, max_nivel
                )
                if sub_arvore:
                    resultado['subcategorias'].append(sub_arvore)
                else:
                    resultado['subcategorias'].append(sub)
            
            return resultado
            
        except Exception as e:
            print(f"   ⚠️  Erro em {cat_info['nome']}: {str(e)[:40]}")
            return {
                'id': cat_info['id'],
                'nome': cat_info['nome'],
                'url': cat_info['url'],
                'nivel': nivel,
                'subcategorias': []
            }
    
    async def _extrair_subcategorias_pagina(self, page, pai_id):
        """Extrai subcategorias da página atual"""
        subcategorias = []
        
        seletores = [
            '.category-list a',
            '.subcategory-item',
            '[data-testid*="subcategory"]',
            'a[href*="/cat."]',
            '.shopee-category-item',
            '.category-sidebar a',
        ]
        
        for seletor in seletores:
            try:
                elementos = await page.query_selector_all(seletor)
                
                for elem in elementos:
                    try:
                        href = await elem.get_attribute('href')
                        nome = await elem.inner_text()
                        
                        if href and nome:
                            nome = nome.strip()
                            cat_id = self._extrair_id(href)
                            
                            # Verificar se é subcategoria válida (diferente do pai)
                            if cat_id and cat_id != pai_id and len(nome) > 1:
                                if not any(s['id'] == cat_id for s in subcategorias):
                                    subcategorias.append({
                                        'id': cat_id,
                                        'nome': nome[:100],
                                        'url': href if href.startswith('http') else f"{BASE_URL}{href}"
                                    })
                    except:
                        continue
                
                if len(subcategorias) > 5:
                    break
                    
            except:
                continue
        
        return subcategorias
    
    def _extrair_id(self, href):
        """Extrai ID da categoria da URL"""
        try:
            if 'cat.' in href:
                parts = href.split('cat.')
                if len(parts) > 1:
                    return parts[1].split('.')[0].split('/')[0].split('?')[0]
            return href.split('/')[-1].split('?')[0][:50]
        except:
            return None
    
    def _categorias_padrao(self):
        """Lista padrão de categorias Shopee conhecidas"""
        return [
            {'id': '110', 'nome': 'Roupas Femininas', 'url': f'{BASE_URL}/Roupas-Femininas-cat.110'},
            {'id': '111', 'nome': 'Sapatos Femininos', 'url': f'{BASE_URL}/Sapatos-Femininos-cat.111'},
            {'id': '130', 'nome': 'Celulares e Dispositivos', 'url': f'{BASE_URL}/Celulares-e-Dispositivos-cat.130'},
            {'id': '181', 'nome': 'Casa e Construção', 'url': f'{BASE_URL}/Casa-e-Construcao-cat.181'},
            {'id': '112', 'nome': 'Roupas Masculinas', 'url': f'{BASE_URL}/Roupas-Masculinas-cat.112'},
            {'id': '113', 'nome': 'Calçados Masculinos', 'url': f'{BASE_URL}/Calcados-Masculinos-cat.113'},
        ]
    
    def _salvar_resultados(self, estrutura):
        """Salva resultados em JSON e Markdown"""
        
        # JSON
        json_path = OUTPUT_DIR / "shopee_categorias_hierarquia_completa.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(estrutura, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 JSON: {json_path}")
        
        # Markdown
        md_path = OUTPUT_DIR / "shopee_categorias_hierarquia_completa.md"
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write("# Shopee Brasil - Hierarquia Completa de Categorias\n\n")
            f.write(f"> Data: 2026-03-30\n")
            f.write(f"> Método: Navegação recursiva via Playwright\n\n")
            
            f.write("## Estatísticas\n\n")
            f.write(f"- Categorias principais: {len(estrutura)}\n")
            f.write(f"- Nível 1: {self.contador['nivel_1']}\n")
            f.write(f"- Nível 2: {self.contador['nivel_2']}\n")
            f.write(f"- **Total estimado:** {self.contador['total']}\n\n")
            
            f.write("---\n\n")
            
            # Escrever árvore
            for cat in estrutura:
                self._escrever_categoria_md(f, cat, nivel=1)
        
        print(f"📝 Markdown: {md_path}")
        
        # Estatísticas
        print(f"\n📊 Resumo:")
        print(f"   - Principais: {len(estrutura)}")
        print(f"   - Nível 1: {self.contador['nivel_1']}")
        print(f"   - Nível 2+: {self.contador['nivel_2']}")
        print(f"   - Total: {self.contador['total']}")
    
    def _escrever_categoria_md(self, f, cat, nivel=1):
        """Escreve categoria recursivamente em Markdown"""
        prefix = "#" * (nivel + 1)
        f.write(f"{prefix} {cat['nome']}\n\n")
        f.write(f"**ID:** `{cat['id']}` | **Nível:** {cat.get('nivel', '?')}\n\n")
        
        if 'subcategorias' in cat and cat['subcategorias']:
            for sub in cat['subcategorias']:
                self._escrever_categoria_md(f, sub, nivel + 1)
        
        f.write("\n")

async def main():
    extrator = ExtratorShopeeCompleto()
    await extrator.extrair()
    print("\n✅ Concluído!")

if __name__ == "__main__":
    asyncio.run(main())
