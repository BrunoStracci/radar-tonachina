#!/usr/bin/env python3
"""
Extrator Shopee com técnicas avançadas de evasão
- Playwright stealth mode
- Fake user agents
- Delay humanizado
- Comportamento realista
"""
import asyncio
import json
import random
from pathlib import Path
from playwright.async_api import async_playwright
from playwright_stealth import Stealth
from fake_useragent import UserAgent

BASE_URL = "https://shopee.com.br"
OUTPUT_DIR = Path("dados")

class ExtratorShopeeStealth:
    def __init__(self):
        self.categorias = []
        self.ua = UserAgent()
        
    async def extrair(self):
        async with async_playwright() as p:
            # Launch com args para evitar detecção
            browser = await p.chromium.launch(
                headless=False,  # Headless=False é menos detectável
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process',
                ]
            )
            
            # Contexto com configurações realistas
            context = await browser.new_context(
                user_agent=self.ua.random,
                viewport={'width': 1920, 'height': 1080},
                locale='pt-BR',
                timezone_id='America/Sao_Paulo',
            )
            
            # Desabilitar webdriver
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
            """)
            
            page = await context.new_page()
            
            # Aplicar stealth
            stealth = Stealth()
            await stealth.apply_stealth_async(page)
            
            print("🌐 Acessando Shopee com stealth mode...")
            
            # Navegar com comportamento humano
            await page.goto(BASE_URL, wait_until="domcontentloaded")
            await self._human_delay(3, 6)
            
            # Scroll humanizado
            await self._human_scroll(page)
            
            print("🔍 Procurando menu de categorias...")
            
            # Tentar encontrar categorias
            categorias = await self._extrair_categorias_menu(page)
            
            if len(categorias) == 0:
                print("⚠️  Nenhuma categoria encontrada no menu")
                print("📸 Salvando screenshot para análise...")
                await page.screenshot(path='dados/debug/shopee_stealth.png')
                
                # Tentar extrair do HTML
                print("🔍 Analisando HTML...")
                html = await page.content()
                with open('dados/debug/shopee_stealth.html', 'w', encoding='utf-8') as f:
                    f.write(html)
            
            print(f"✅ {len(categorias)} categorias encontradas")
            
            # Para cada categoria, extrair subcategorias
            for i, cat in enumerate(categorias[:10]):
                print(f"\n🔎 [{i+1}/{len(categorias)}] {cat['nome']}")
                cat['subcategorias'] = await self._extrair_subcategorias(page, cat)
                self.categorias.append(cat)
                await self._human_delay(2, 4)
            
            await browser.close()
            self._salvar_resultados()
            
    async def _human_delay(self, min_sec=1, max_sec=3):
        """Delay aleatório simulando comportamento humano"""
        delay = random.uniform(min_sec, max_sec)
        await asyncio.sleep(delay)
    
    async def _human_scroll(self, page):
        """Scroll humanizado"""
        for _ in range(random.randint(2, 5)):
            await page.mouse.wheel(0, random.randint(300, 700))
            await self._human_delay(0.5, 1.5)
    
    async def _extrair_categorias_menu(self, page):
        """Extrai categorias do menu"""
        categorias = []
        
        # Tentar clicar em "Categorias"
        try:
            await page.click('text=Categorias', timeout=5000)
            await self._human_delay(2, 3)
        except:
            pass
        
        # Múltiplos seletores
        seletores = [
            '.shopee-category-list .category-item',
            '[data-testid="category-list"] a',
            '.header-category-list a',
            '.category-menu a',
            '.home-category-list__category',
            'a[href*="cat.110"]',  # IDs de categoria conhecidos
        ]
        
        for seletor in seletores:
            try:
                elems = await page.query_selector_all(seletor)
                for elem in elems[:30]:
                    try:
                        href = await elem.get_attribute('href')
                        nome = await elem.inner_text()
                        if href and nome and len(nome.strip()) > 1:
                            cat_id = self._extrair_id(href)
                            if cat_id:
                                categorias.append({
                                    'id': cat_id,
                                    'nome': nome.strip()[:100],
                                    'url': href if href.startswith('http') else f"{BASE_URL}{href}"
                                })
                    except:
                        continue
                if len(categorias) > 5:
                    break
            except:
                continue
        
        return categorias
    
    async def _extrair_subcategorias(self, page, cat_info):
        """Extrai subcategorias de uma categoria"""
        try:
            await page.goto(cat_info['url'], wait_until="domcontentloaded")
            await self._human_delay(2, 4)
            await self._human_scroll(page)
            
            subcategorias = []
            
            # Seletores para subcategorias
            seletores = [
                '.category-list a',
                '.subcategory-item',
                '[data-testid*="subcategory"]',
                'a[href*="cat."]',  # URLs de categoria
            ]
            
            for seletor in seletores:
                try:
                    elems = await page.query_selector_all(seletor)
                    for elem in elems[:15]:
                        try:
                            href = await elem.get_attribute('href')
                            nome = await elem.inner_text()
                            if href and nome:
                                sub_id = self._extrair_id(href)
                                if sub_id and sub_id != cat_info['id']:
                                    subcategorias.append({
                                        'id': sub_id,
                                        'nome': nome.strip()[:100],
                                        'url': href if href.startswith('http') else f"{BASE_URL}{href}"
                                    })
                        except:
                            continue
                    if len(subcategorias) > 3:
                        break
                except:
                    continue
            
            print(f"   ✅ {len(subcategorias)} subcategorias")
            return subcategorias
            
        except Exception as e:
            print(f"   ⚠️  Erro: {str(e)[:50]}")
            return []
    
    def _extrair_id(self, href):
        """Extrai ID da categoria da URL"""
        try:
            if 'cat.' in href:
                parts = href.split('cat.')
                if len(parts) > 1:
                    return parts[1].split('.')[0].split('/')[0].split('?')[0]
            return None
        except:
            return None
    
    def _salvar_resultados(self):
        """Salva resultados"""
        json_path = OUTPUT_DIR / "shopee_categorias_stealth.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.categorias, f, ensure_ascii=False, indent=2)
        
        md_path = OUTPUT_DIR / "shopee_categorias_stealth.md"
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write("# Shopee Brasil - Categorias (Stealth Mode)\n\n")
            f.write(f"> Data: 2026-03-30\n")
            f.write(f"> Método: Playwright Stealth\n\n")
            
            for cat in self.categorias:
                f.write(f"## {cat['nome']}\n\n")
                f.write(f"**ID:** {cat['id']}\n\n")
                if cat['subcategorias']:
                    f.write("**Subcategorias:**\n")
                    for sub in cat['subcategorias']:
                        f.write(f"- {sub['nome']} ({sub['id']})\n")
                    f.write("\n")
        
        total_subs = sum(len(c['subcategorias']) for c in self.categorias)
        print(f"\n📊 Estatísticas:")
        print(f"   - Principais: {len(self.categorias)}")
        print(f"   - Subcategorias: {total_subs}")
        print(f"   - Total: {len(self.categorias) + total_subs}")
        print(f"\n💾 Arquivos salvos!")

async def main():
    extrator = ExtratorShopeeStealth()
    await extrator.extrair()
    print("\n✅ Concluído!")

if __name__ == "__main__":
    asyncio.run(main())
