#!/usr/bin/env python3
"""
Extrator completo de categorias do Mercado Livre Brasil
Navega recursivamente por toda a hierarquia de categorias
"""
import asyncio
import json
from playwright.async_api import async_playwright
from pathlib import Path

BASE_URL = "https://www.mercadolivre.com.br"
OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)

class ExtratorCategoriasML:
    def __init__(self):
        self.categorias = []
        self.visitados = set()
        
    async def extrair(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
            
            print("🌐 Acessando Mercado Livre...")
            await page.goto(BASE_URL, wait_until="networkidle")
            await page.wait_for_timeout(3000)
            
            # Tentar encontrar o menu de categorias
            print("🔍 Procurando menu de categorias...")
            
            # Método 1: Clicar em "Categorias" no menu
            try:
                await page.click('text=Categorias', timeout=5000)
                await page.wait_for_timeout(2000)
                print("✅ Menu de categorias aberto")
            except:
                print("⚠️  Não encontrou link 'Categorias', tentando alternativas...")
            
            # Método 2: Acessar URL direta de categorias
            await page.goto(f"{BASE_URL}/categorias", wait_until="networkidle")
            await page.wait_for_timeout(3000)
            
            print("📂 Extraindo categorias principais...")
            
            # Extrair categorias principais
            categorias_principais = await self._extrair_categorias_nivel(page, 1)
            
            print(f"\n📊 Encontradas {len(categorias_principais)} categorias principais")
            
            # Para cada categoria principal, extrair subcategorias
            for i, cat in enumerate(categorias_principais):
                print(f"\n🔎 [{i+1}/{len(categorias_principais)}] Explorando: {cat['nome']}")
                cat['subcategorias'] = await self._explorar_subcategorias(page, cat['url'], nivel=2)
                self.categorias.append(cat)
            
            await browser.close()
            
            # Salvar resultados
            self._salvar_resultados()
            
            return self.categorias
    
    async def _extrair_categorias_nivel(self, page, nivel):
        """Extrai categorias de um nível específico"""
        categorias = []
        
        # Seletores comuns para categorias no ML
        seletores = [
            '.categories__wrapper a',
            '.category-list a',
            '.categories a',
            'a[href*="/c/"]',
            '.nav-categories a',
            '[data-testid="category-item"] a',
            '.category-item a',
        ]
        
        for seletor in seletores:
            try:
                elementos = await page.query_selector_all(seletor)
                
                for elem in elementos[:50]:  # Limitar para evitar excesso
                    try:
                        href = await elem.get_attribute('href')
                        nome = await elem.inner_text()
                        
                        if href and nome and '/c/' in href:
                            nome = nome.strip()
                            if nome and nome not in [c['nome'] for c in categorias]:
                                categorias.append({
                                    'nome': nome,
                                    'url': href if href.startswith('http') else f"{BASE_URL}{href}",
                                    'nivel': nivel
                                })
                    except:
                        continue
                
                if len(categorias) > 10:
                    break
                    
            except:
                continue
        
        return categorias
    
    async def _explorar_subcategorias(self, page, url, nivel, max_nivel=4):
        """Explora subcategorias recursivamente"""
        if nivel > max_nivel or url in self.visitados:
            return []
        
        self.visitados.add(url)
        
        try:
            await page.goto(url, wait_until="networkidle", timeout=15000)
            await page.wait_for_timeout(2000)
            
            subcategorias = await self._extrair_categorias_nivel(page, nivel)
            
            print(f"   📁 Nível {nivel}: {len(subcategorias)} categorias encontradas")
            
            # Recursão para próximo nível
            for sub in subcategorias:
                if nivel < max_nivel:
                    sub['subcategorias'] = await self._explorar_subcategorias(
                        page, sub['url'], nivel + 1, max_nivel
                    )
            
            return subcategorias
            
        except Exception as e:
            print(f"   ⚠️  Erro ao acessar {url}: {str(e)[:50]}")
            return []
    
    def _salvar_resultados(self):
        """Salva os resultados em JSON e Markdown"""
        # Salvar JSON
        json_path = OUTPUT_DIR / "mercado_livre_categorias_completo.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.categorias, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 JSON salvo em: {json_path}")
        
        # Salvar Markdown
        md_path = OUTPUT_DIR / "mercado_livre_categorias_completo.md"
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write("# Categorias Mercado Livre - Hierarquia Completa\n\n")
            f.write(f"> Data de extração: 2026-03-30\n")
            f.write(f"> Total de categorias principais: {len(self.categorias)}\n\n")
            
            self._escrever_categorias_md(f, self.categorias, nivel=1)
        
        print(f"📝 Markdown salvo em: {md_path}")
        
        # Estatísticas
        total = self._contar_total(self.categorias)
        print(f"\n📊 Estatísticas:")
        print(f"   - Categorias principais: {len(self.categorias)}")
        print(f"   - Total na hierarquia: {total}")
    
    def _escrever_categorias_md(self, f, categorias, nivel=1):
        """Escreve categorias recursivamente em Markdown"""
        for cat in categorias:
            prefix = "  " * (nivel - 1)
            f.write(f"{prefix}{'#' * nivel} {cat['nome']}\n\n")
            
            if 'url' in cat:
                f.write(f"{prefix}**URL:** {cat['url']}\n\n")
            
            if 'subcategorias' in cat and cat['subcategorias']:
                self._escrever_categorias_md(f, cat['subcategorias'], nivel + 1)
    
    def _contar_total(self, categorias):
        """Conta total de categorias na hierarquia"""
        total = len(categorias)
        for cat in categorias:
            if 'subcategorias' in cat and cat['subcategorias']:
                total += self._contar_total(cat['subcategorias'])
        return total

async def main():
    extrator = ExtratorCategoriasML()
    await extrator.extrair()
    print("\n✅ Extração concluída!")

if __name__ == "__main__":
    asyncio.run(main())
