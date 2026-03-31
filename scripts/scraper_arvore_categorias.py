#!/usr/bin/env python3
"""
Scraper da Árvore de Categorias Shopee
Acessa o recurso oficial que deve ter todas as categorias
"""

import asyncio
import json
import csv
from pathlib import Path
from playwright.async_api import async_playwright, Page

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


class ScraperArvoreShopee:
    def __init__(self):
        self.todas_categorias = []
        self.url_base = "https://seller.shopee.com.br"
        
    async def extrair_arvore(self):
        print("=" * 70)
        print("SCRAPER - ÁRVORE DE CATEGORIAS SHOPEE")
        print("=" * 70)
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page(viewport={'width': 1920, 'height': 1080})
            
            try:
                # Tenta acessar diretamente a árvore de categorias
                urls_tentar = [
                    "https://seller.shopee.com.br/portal/product/category",
                    "https://seller.shopee.com.br/portal/product/mass-upload",
                    "https://seller.shopee.com.br/edu/category-guide/",
                ]
                
                for url in urls_tentar:
                    print(f"\n[INFO] Tentando: {url}")
                    
                    try:
                        await page.goto(url, wait_until="networkidle", timeout=30000)
                        await page.wait_for_timeout(3000)
                        
                        # Procura por link da árvore de categorias
                        arvore_link = await page.evaluate("""
                            () => {
                                // Procura por links que contenham "category" ou "tree"
                                const links = document.querySelectorAll('a[href*="category"], a[href*="tree"]');
                                for (const link of links) {
                                    const texto = link.textContent?.toLowerCase();
                                    if (texto?.includes('árvore') || texto?.includes('tree') || 
                                        texto?.includes('categoria')) {
                                        return link.href;
                                    }
                                }
                                return null;
                            }
                        """)
                        
                        if arvore_link:
                            print(f"[OK] Link da árvore encontrado: {arvore_link}")
                            await page.goto(arvore_link, wait_until="networkidle", timeout=30000)
                            await page.wait_for_timeout(3000)
                            break
                            
                    except Exception as e:
                        print(f"[AVISO] Erro: {e}")
                        continue
                
                # Tenta extrair dados da API/JSON
                print("\n[INFO] Procurando dados de categorias...")
                
                # Intercepta requisições de rede
                categorias_api = []
                
                async def handle_response(response):
                    if 'category' in response.url.lower() or 'tree' in response.url.lower():
                        try:
                            data = await response.json()
                            categorias_api.append({
                                'url': response.url,
                                'data': data
                            })
                            print(f"[OK] API encontrada: {response.url}")
                        except:
                            pass
                
                page.on("response", handle_response)
                
                # Recarrega para capturar requisições
                await page.reload(wait_until="networkidle")
                await page.wait_for_timeout(5000)
                
                # Salva dados capturados
                if categorias_api:
                    debug_path = OUTPUT_DIR / "shopee_api_categorias.json"
                    with open(debug_path, 'w', encoding='utf-8') as f:
                        json.dump(categorias_api, f, ensure_ascii=False, indent=2)
                    print(f"\n[INFO] Dados da API salvos: {debug_path}")
                
                # Tenta extrair via JavaScript do DOM
                print("\n[INFO] Extraindo do DOM...")
                dados_dom = await self._extrair_do_dom(page)
                
                if dados_dom:
                    print(f"[OK] {len(dados_dom)} categorias extraídas do DOM")
                    self.todas_categorias.extend(dados_dom)
                
                # Salva HTML para análise
                html = await page.content()
                html_path = OUTPUT_DIR / "shopee_arvore.html"
                with open(html_path, 'w', encoding='utf-8') as f:
                    f.write(html)
                print(f"[INFO] HTML salvo: {html_path}")
                
            except Exception as e:
                print(f"[ERRO] {e}")
                import traceback
                traceback.print_exc()
            finally:
                await browser.close()
    
    async def _extrair_do_dom(self, page: Page):
        """Tenta extrair categorias do DOM"""
        try:
            return await page.evaluate("""
                () => {
                    const resultado = [];
                    
                    // Procura por elementos de árvore/lista
                    const seletores = [
                        '.category-tree',
                        '.tree-node',
                        '[class*="category"]',
                        '[class*="tree"]',
                        'ul li',
                        '.list-item'
                    ];
                    
                    for (const seletor of seletores) {
                        const elementos = document.querySelectorAll(seletor);
                        if (elementos.length > 20) {
                            // Pode ser a árvore
                            for (const el of elementos) {
                                const texto = el.textContent?.trim();
                                const id = el.getAttribute('data-id') || 
                                          el.getAttribute('data-category-id') ||
                                          el.id;
                                
                                if (texto && texto.length > 0 && texto.length < 100) {
                                    resultado.push({
                                        texto: texto,
                                        id: id,
                                        html: el.outerHTML.substring(0, 200)
                                    });
                                }
                            }
                            
                            if (resultado.length > 0) break;
                        }
                    }
                    
                    return resultado;
                }
            """)
        except:
            return []
    
    def salvar_csv(self):
        """Salva CSV"""
        if not self.todas_categorias:
            print("[AVISO] Nenhuma categoria para salvar")
            return
        
        csv_path = OUTPUT_DIR / "shopee_categorias_arvore.csv"
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['TEXTO', 'ID', 'HTML_PREVIEW'])
            for c in self.todas_categorias:
                writer.writerow([c['texto'], c.get('id', ''), c.get('html', '')[:100]])
        
        print(f"\n[OK] CSV salvo: {csv_path}")
        print(f"   Total: {len(self.todas_categorias)} itens")


async def main():
    scraper = ScraperArvoreShopee()
    await scraper.extrair_arvore()
    scraper.salvar_csv()


if __name__ == "__main__":
    asyncio.run(main())
