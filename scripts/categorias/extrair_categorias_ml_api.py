#!/usr/bin/env python3
"""
Extrator de categorias Mercado Livre via API/sites list
Usa endpoints públicos do ML
"""
import asyncio
import json
import requests
from pathlib import Path

BASE_URL = "https://api.mercadolibre.com"
SITE_ID = "MLB"  # Brasil
OUTPUT_DIR = Path("dados")

class ExtratorCategoriasML:
    def __init__(self):
        self.categorias = []
        
    async def extrair(self):
        print("🌐 Obtendo categorias do Mercado Livre via API...")
        
        # 1. Obter categorias principais
        url = f"{BASE_URL}/sites/{SITE_ID}/categories"
        
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            categorias_principais = response.json()
            
            print(f"📊 {len(categorias_principais)} categorias principais encontradas")
            
            # 2. Para cada categoria, obter subcategorias
            for i, cat in enumerate(categorias_principais):
                print(f"\n🔎 [{i+1}/{len(categorias_principais)}] {cat['name']}")
                
                categoria = {
                    'id': cat['id'],
                    'nome': cat['name'],
                    'url': f"https://www.mercadolivre.com.br/c/{cat['id']}",
                    'subcategorias': []
                }
                
                # Obter detalhes da categoria (inclui subcategorias)
                try:
                    subcats = await self._obter_subcategorias(cat['id'])
                    categoria['subcategorias'] = subcats
                    print(f"   ✅ {len(subcats)} subcategorias")
                except Exception as e:
                    print(f"   ⚠️  Erro: {str(e)[:50]}")
                
                self.categorias.append(categoria)
                
                # Delay para não sobrecarregar API
                await asyncio.sleep(0.3)
            
            # Salvar resultados
            self._salvar_resultados()
            
        except Exception as e:
            print(f"❌ Erro na API: {e}")
    
    async def _obter_subcategorias(self, cat_id):
        """Obtém subcategorias de uma categoria via API"""
        url = f"{BASE_URL}/categories/{cat_id}"
        
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        subcategorias = []
        
        # Children são as subcategorias
        if 'children_categories' in data:
            for child in data['children_categories']:
                subcategorias.append({
                    'id': child['id'],
                    'nome': child['name'],
                    'url': f"https://www.mercadolivre.com.br/c/{child['id']}"
                })
                
                # Se tiver mais níveis, buscar recursivamente (com limite)
                if len(subcategorias) < 50:  # Limitar para não exagerar
                    try:
                        sub_subs = await self._obter_subcategorias_nivel2(child['id'])
                        if sub_subs:
                            subcategorias[-1]['subcategorias'] = sub_subs
                    except:
                        pass
        
        return subcategorias
    
    async def _obter_subcategorias_nivel2(self, cat_id):
        """Obtém sub-subcategorias"""
        url = f"{BASE_URL}/categories/{cat_id}"
        
        try:
            response = requests.get(url, timeout=10)
            data = response.json()
            
            subs = []
            if 'children_categories' in data:
                for child in data['children_categories'][:20]:  # Limitar
                    subs.append({
                        'id': child['id'],
                        'nome': child['name'],
                        'url': f"https://www.mercadolivre.com.br/c/{child['id']}"
                    })
            return subs
        except:
            return []
    
    def _salvar_resultados(self):
        """Salva os resultados"""
        # JSON
        json_path = OUTPUT_DIR / "ml_categorias_api.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.categorias, f, ensure_ascii=False, indent=2)
        
        # Markdown
        md_path = OUTPUT_DIR / "ml_categorias_api.md"
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write("# Categorias Mercado Livre Brasil - API Oficial\n\n")
            f.write(f"> Data: 2026-03-30\n")
            f.write(f"> Fonte: API Mercado Libre\n\n")
            
            for cat in self.categorias:
                f.write(f"## {cat['nome']} (ID: {cat['id']})\n\n")
                
                if cat['subcategorias']:
                    f.write("### Subcategorias\n\n")
                    for sub in cat['subcategorias']:
                        f.write(f"- **{sub['nome']}** (`{sub['id']}`)\n")
                        
                        # Se tiver sub-subcategorias
                        if 'subcategorias' in sub and sub['subcategorias']:
                            for sub2 in sub['subcategorias']:
                                f.write(f"  - {sub2['nome']} (`{sub2['id']}`)\n")
                    f.write("\n")
                else:
                    f.write("*Sem subcategorias*\n\n")
                
                f.write("---\n\n")
        
        # Lista simples
        txt_path = OUTPUT_DIR / "ml_categorias_api_lista.txt"
        with open(txt_path, 'w', encoding='utf-8') as f:
            for cat in self.categorias:
                f.write(f"{cat['nome']}\n")
                for sub in cat['subcategorias']:
                    f.write(f"  - {sub['nome']}\n")
                    if 'subcategorias' in sub and sub['subcategorias']:
                        for sub2 in sub['subcategorias']:
                            f.write(f"    - {sub2['nome']}\n")
                f.write("\n")
        
        # Estatísticas
        total_subs = sum(len(c['subcategorias']) for c in self.categorias)
        total_nivel2 = sum(
            len(sub.get('subcategorias', [])) 
            for c in self.categorias 
            for sub in c['subcategorias']
        )
        
        print(f"\n📊 Estatísticas:")
        print(f"   - Categorias principais: {len(self.categorias)}")
        print(f"   - Subcategorias (nível 1): {total_subs}")
        print(f"   - Sub-subcategorias (nível 2): {total_nivel2}")
        print(f"   - Total: {len(self.categorias) + total_subs + total_nivel2}")
        print(f"\n💾 Arquivos salvos em: {OUTPUT_DIR}/")

async def main():
    extrator = ExtratorCategoriasML()
    await extrator.extrair()
    print("\n✅ Concluído!")

if __name__ == "__main__":
    asyncio.run(main())
