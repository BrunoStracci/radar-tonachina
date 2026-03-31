#!/usr/bin/env python3
"""
Extrator de categorias Mercado Livre - Abordagem alternativa
Usa user agent mobile e esperas maiores
"""
import asyncio
import json
from playwright.async_api import async_playwright
from pathlib import Path

BASE_URL = "https://www.mercadolivre.com.br"
OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)

# Lista conhecida de categorias principais do ML (obtida manualmente)
CATEGORIAS_PRINCIPAIS = [
    ("MLB5672", "Acessórios para Veículos"),
    ("MLB27195", "Agro"),
    ("MLB1403", "Alimentos e Bebidas"),
    ("MLB1071", "Animais"),
    ("MLB1367", "Antiguidades e Coleções"),
    ("MLB1368", "Arte, Papelaria e Armarinho"),
    ("MLB1384", "Bebês"),
    ("MLB1246", "Beleza e Cuidado Pessoal"),
    ("MLB1132", "Brinquedos e Hobbies"),
    ("MLB1430", "Calçados, Roupas e Bolsas"),
    ("MLB1039", "Câmeras e Acessórios"),
    ("MLB1743", "Carros, Motos e Outros"),
    ("MLB1574", "Casa, Móveis e Decoração"),
    ("MLB1051", "Celulares e Telefones"),
    ("MLB1500", "Construção"),
    ("MLB5726", "Eletrodomésticos"),
    ("MLB1000", "Eletrônicos, Áudio e Vídeo"),
    ("MLB1276", "Esportes e Fitness"),
    ("MLB263532", "Ferramentas"),
    ("MLB12404", "Festas e Lembrancinhas"),
    ("MLB1144", "Games"),
    ("MLB1459", "Imóveis"),
    ("MLB1499", "Indústria e Comércio"),
    ("MLB1648", "Informática"),
    ("MLB218519", "Ingressos"),
    ("MLB1182", "Instrumentos Musicais"),
    ("MLB3937", "Joias e Relógios"),
    ("MLB1196", "Livros, Revistas e Comics"),
    ("MLB1168", "Música, Filmes e Seriados"),
    ("MLB264586", "Saúde"),
    ("MLB1953", "Serviços"),
    ("MLB1540", "Serviços de Vehículos"),
]

class ExtratorCategoriasML:
    def __init__(self):
        self.categorias = []
        
    async def extrair(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            
            # Usar user agent mobile para evitar bloqueios
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()
            
            print("🌐 Iniciando extração de categorias do Mercado Livre...")
            print(f"📊 Total de categorias principais: {len(CATEGORIAS_PRINCIPAIS)}")
            
            # Extrair subcategorias para cada categoria principal
            for i, (cat_id, cat_nome) in enumerate(CATEGORIAS_PRINCIPAIS):
                print(f"\n🔎 [{i+1}/{len(CATEGORIAS_PRINCIPAIS)}] {cat_nome}")
                
                categoria = {
                    'id': cat_id,
                    'nome': cat_nome,
                    'url': f"{BASE_URL}/c/{cat_id}",
                    'subcategorias': []
                }
                
                # Tentar extrair subcategorias
                try:
                    subcategorias = await self._extrair_subcategorias(page, cat_id)
                    categoria['subcategorias'] = subcategorias
                    print(f"   ✅ {len(subcategorias)} subcategorias encontradas")
                except Exception as e:
                    print(f"   ⚠️  Erro: {str(e)[:50]}")
                
                self.categorias.append(categoria)
            
            await browser.close()
            
            # Salvar resultados
            self._salvar_resultados()
            
            return self.categorias
    
    async def _extrair_subcategorias(self, page, cat_id, max_tentativas=3):
        """Extrai subcategorias de uma categoria"""
        url = f"{BASE_URL}/c/{cat_id}"
        
        for tentativa in range(max_tentativas):
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(3000)
                
                subcategorias = []
                
                # Múltiplos seletores para encontrar subcategorias
                seletores = [
                    'a[href*="/c/"]',
                    '.category-item a',
                    '[data-testid="category-item"] a',
                    '.categories a',
                    'h2 a',
                    'h3 a',
                    '.item a',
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
                                    # Extrair ID da categoria da URL
                                    if '/c/' in href:
                                        parts = href.split('/c/')
                                        if len(parts) > 1:
                                            sub_id = parts[1].split('-')[0].split('?')[0].split('#')[0]
                                            # Verificar se é subcategoria válida (IDs diferentes)
                                            if sub_id and sub_id != cat_id and len(nome) > 1:
                                                # Evitar duplicatas
                                                if not any(s['id'] == sub_id for s in subcategorias):
                                                    subcategorias.append({
                                                        'id': sub_id,
                                                        'nome': nome,
                                                        'url': href if href.startswith('http') else f"{BASE_URL}{href}"
                                                    })
                            except:
                                continue
                        
                        if len(subcategorias) > 0:
                            break
                            
                    except:
                        continue
                
                return subcategorias
                
            except Exception as e:
                if tentativa == max_tentativas - 1:
                    raise e
                await asyncio.sleep(2)
        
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
            f.write("# Categorias Mercado Livre Brasil - Hierarquia Completa\n\n")
            f.write(f"> Data de extração: 2026-03-30\n")
            f.write(f"> Total de categorias principais: {len(self.categorias)}\n\n")
            
            for cat in self.categorias:
                f.write(f"## {cat['nome']}\n\n")
                f.write(f"**ID:** {cat['id']}\n\n")
                f.write(f"**URL:** {cat['url']}\n\n")
                
                if cat['subcategorias']:
                    f.write("### Subcategorias\n\n")
                    for sub in cat['subcategorias']:
                        f.write(f"- **{sub['nome']}** (ID: {sub['id']})\n")
                        f.write(f"  - URL: {sub['url']}\n\n")
                else:
                    f.write("*Sem subcategorias encontradas*\n\n")
                
                f.write("---\n\n")
        
        print(f"📝 Markdown salvo em: {md_path}")
        
        # Estatísticas
        total_subs = sum(len(c['subcategorias']) for c in self.categorias)
        print(f"\n📊 Estatísticas:")
        print(f"   - Categorias principais: {len(self.categorias)}")
        print(f"   - Subcategorias totais: {total_subs}")
        
        # Salvar lista simples para referência rápida
        txt_path = OUTPUT_DIR / "mercado_livre_categorias_lista.txt"
        with open(txt_path, 'w', encoding='utf-8') as f:
            for cat in self.categorias:
                f.write(f"{cat['nome']}\n")
                for sub in cat['subcategorias']:
                    f.write(f"  - {sub['nome']}\n")
                f.write("\n")
        
        print(f"📄 Lista TXT salva em: {txt_path}")

async def main():
    extrator = ExtratorCategoriasML()
    await extrator.extrair()
    print("\n✅ Extração concluída!")

if __name__ == "__main__":
    asyncio.run(main())
