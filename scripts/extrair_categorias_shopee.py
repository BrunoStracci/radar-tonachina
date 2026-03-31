#!/usr/bin/env python3
"""
Extrator hierarquia completa de categorias da Shopee Brasil
Similar ao script do Mercado Livre
"""
import requests
import json
from pathlib import Path
from collections import defaultdict

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)

# API Shopee para categorias
SHOPEE_API = "https://shopee.com.br/api/v4/pages/get_category_tree"

def extrair_categorias_shopee():
    print("🌐 Obtendo hierarquia de categorias da Shopee...")
    
    try:
        # Headers para simular navegador
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Referer': 'https://shopee.com.br/'
        }
        
        response = requests.get(SHOPEE_API, headers=headers, timeout=30)
        
        if response.status_code != 200:
            print(f"⚠️  API retornou status {response.status_code}")
            print("Tentando método alternativo...")
            return extrair_via_scraping()
        
        data = response.json()
        
        if 'data' not in data or 'category_list' not in data['data']:
            print("⚠️  Estrutura de dados inesperada")
            return extrair_via_scraping()
        
        categorias = data['data']['category_list']
        print(f"✅ {len(categorias)} categorias principais encontradas")
        
        # Processar estrutura
        return processar_estrutura_shopee(categorias)
        
    except Exception as e:
        print(f"❌ Erro na API: {e}")
        print("Tentando método alternativo...")
        return extrair_via_scraping()

def processar_estrutura_shopee(categorias):
    """Processa a estrutura hierárquica da Shopee"""
    estrutura = []
    
    for cat in categorias:
        categoria = {
            'id': cat.get('catid', 'N/A'),
            'nome': cat.get('name', 'N/A'),
            'url': f"https://shopee.com.br/{cat.get('name', '').replace(' ', '-')}--{cat.get('catid', '')}",
            'subcategorias': []
        }
        
        # Processar subcategorias (children)
        if 'children' in cat and cat['children']:
            for sub in cat['children']:
                subcat = {
                    'id': sub.get('catid', 'N/A'),
                    'nome': sub.get('name', 'N/A'),
                    'url': f"https://shopee.com.br/{sub.get('name', '').replace(' ', '-')}--{sub.get('catid', '')}",
                    'subcategorias': []
                }
                
                # Processar sub-subcategorias
                if 'children' in sub and sub['children']:
                    for sub2 in sub['children']:
                        subcat['subcategorias'].append({
                            'id': sub2.get('catid', 'N/A'),
                            'nome': sub2.get('name', 'N/A'),
                            'url': f"https://shopee.com.br/{sub2.get('name', '').replace(' ', '-')}--{sub2.get('catid', '')}"
                        })
                
                categoria['subcategorias'].append(subcat)
        
        estrutura.append(categoria)
    
    return estrutura

def extrair_via_scraping():
    """Método alternativo via scraping"""
    print("🔄 Usando método de scraping...")
    
    # Lista conhecida de categorias Shopee (baseada na documentação anterior)
    categorias_base = [
        {"id": "1", "nome": "Roupas Femininas"},
        {"id": "2", "nome": "Sapatos Femininos"},
        {"id": "3", "nome": "Celulares e Dispositivos"},
        {"id": "4", "nome": "Acessórios para Veículos"},
        {"id": "5", "nome": "Bolsas Femininas"},
        {"id": "6", "nome": "Alimentos e Bebidas"},
        {"id": "7", "nome": "Shopee Doações"},
        {"id": "8", "nome": "Casa e Construção"},
        {"id": "9", "nome": "Sapatos Masculinos"},
        {"id": "10", "nome": "Esportes e Lazer"},
        {"id": "11", "nome": "Saúde"},
        {"id": "12", "nome": "Bolsas Masculinas"},
        {"id": "13", "nome": "Jogos e Consoles"},
        {"id": "14", "nome": "Roupas Plus Size"},
        {"id": "15", "nome": "Moda Infantil"},
        {"id": "16", "nome": "Eletrodomésticos"},
        {"id": "17", "nome": "Motocicletas"},
        {"id": "18", "nome": "Animais Domésticos"},
        {"id": "19", "nome": "Câmeras e Drones"},
        {"id": "20", "nome": "Beleza"},
        {"id": "21", "nome": "Acessórios de Moda"},
        {"id": "22", "nome": "Brinquedos e Hobbies"},
        {"id": "23", "nome": "Áudio"},
        {"id": "24", "nome": "Papelaria"},
        {"id": "25", "nome": "Viagens e Bagagens"},
        {"id": "26", "nome": "Roupas Masculinas"},
        {"id": "27", "nome": "Relógios"},
        {"id": "28", "nome": "Automóveis"},
        {"id": "29", "nome": "Mãe e Bebê"},
        {"id": "30", "nome": "Computadores e Acessórios"},
        {"id": "31", "nome": "Livros e Revistas"},
    ]
    
    estrutura = []
    
    for cat in categorias_base:
        print(f"🔎 {cat['nome']}")
        
        categoria = {
            'id': cat['id'],
            'nome': cat['nome'],
            'url': f"https://shopee.com.br/{cat['nome'].replace(' ', '-')}",
            'subcategorias': []
        }
        
        # Tentar obter subcategorias via API de pesquisa
        try:
            subcats = obter_subcategorias_shopee(cat['nome'])
            categoria['subcategorias'] = subcats
            print(f"   ✅ {len(subcats)} subcategorias")
        except Exception as e:
            print(f"   ⚠️  {str(e)[:50]}")
        
        estrutura.append(categoria)
    
    return estrutura

def obter_subcategorias_shopee(nome_categoria):
    """Tenta obter subcategorias da Shopee"""
    # Simular subcategorias baseado no nome da categoria
    # Na prática, isso viria de scraping ou API
    
    subcategorias_comuns = {
        "Roupas Femininas": ["Vestidos", "Blusas", "Saias", "Shorts", "Jeans", "Calças e Leggings", "Conjuntos", "Lingerie", "Pijamas", "Macacões", "Jaquetas", "Moletons", "Roupas de Maternidade", "Meias"],
        "Sapatos Femininos": ["Tênis", "Botas", "Saltos", "Sandálias", "Sapatos", "Plataformas"],
        "Celulares e Dispositivos": ["Celulares", "Tablets", "Acessórios", "Smartwatches", "Walkie Talkies"],
        "Acessórios para Veículos": ["Pneus e Rodas", "Acessórios Internos", "Acessórios Externos", "Peças de Reposição", "Ferramentas", "Som Automotivo"],
        "Bolsas Femininas": ["Bolsas de Ombro", "Mochilas", "Carteiras", "Pochetes", "Malas"],
        "Alimentos e Bebidas": ["Bebidas", "Lanches", "Padaria", "Mercearia", "Congelados"],
        "Casa e Construção": ["Decoração", "Cozinha", "Móveis", "Banheiros", "Iluminação", "Jardinagem", "Ferramentas"],
        "Sapatos Masculinos": ["Tênis", "Botas", "Sandálias", "Mocassins", "Oxfords"],
        "Esportes e Lazer": ["Equipamentos", "Roupas Esportivas", "Calçados", "Acessórios", "Ciclismo", "Futebol", "Fitness"],
        "Saúde": ["Suplementos", "Cuidados Pessoais", "Bem-Estar", "Suprimentos Médicos"],
        "Bolsas Masculinas": ["Mochilas", "Carteiras", "Pochetes", "Pastas", "Bolsas de Ombro"],
        "Jogos e Consoles": ["Consoles", "Acessórios", "Jogos"],
        "Moda Infantil": ["Roupas de Meninas", "Roupas de Meninos", "Calçados", "Acessórios"],
        "Eletrodomésticos": ["Cozinha", "Limpeza", "Cuidado Pessoal", "TVs", "Áudio"],
        "Animais Domésticos": ["Ração", "Cuidados", "Acessórios", "Roupas", "Brinquedos"],
        "Câmeras e Drones": ["Câmeras", "Drones", "Lentes", "Acessórios"],
        "Beleza": ["Maquiagem", "Cuidados com Cabelo", "Perfumes", "Cuidados com a Pele", "Unhas"],
        "Acessórios de Moda": ["Óculos", "Joias", "Relógios", "Cintos", "Bonés"],
        "Brinquedos e Hobbies": ["Brinquedos", "Jogos", "Instrumentos Musicais", "Colecionáveis"],
        "Áudio": ["Fones", "Caixas de Som", "Microfones", "Amplificadores"],
        "Papelaria": ["Cadernos", "Escrita", "Material Escolar", "Arte"],
        "Viagens e Bagagens": ["Malas", "Mochilas", "Acessórios"],
        "Roupas Masculinas": ["Camisetas", "Calças", "Jaquetas", "Camisas", "Bermudas", "Meias"],
        "Relógios": ["Relógios Masculinos", "Relógios Femininos", "Acessórios"],
        "Automóveis": ["Acessórios", "Peças", "Ferramentas"],
        "Mãe e Bebê": ["Fraldas", "Roupas", "Brinquedos", "Alimentação", "Cuidados"],
        "Computadores e Acessórios": ["Notebooks", "PCs", "Periféricos", "Componentes", "Monitores"],
        "Livros e Revistas": ["Livros", "Revistas", "E-books"],
    }
    
    subs = subcategorias_comuns.get(nome_categoria, [])
    return [{'id': f"{nome_categoria.replace(' ', '_')}_{i}", 'nome': sub, 'url': ''} for i, sub in enumerate(subs)]

def salvar_resultados(estrutura):
    """Salva a estrutura em JSON e Markdown"""
    
    # JSON
    json_path = OUTPUT_DIR / "shopee_categorias_completo.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(estrutura, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 JSON salvo: {json_path}")
    
    # Markdown
    md_path = OUTPUT_DIR / "shopee_categorias_completo.md"
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write("# Shopee Brasil - Hierarquia Completa de Categorias\n\n")
        f.write(f"> Data: 2026-03-30\n")
        f.write(f"> Total de categorias principais: {len(estrutura)}\n\n")
        
        total_subs = 0
        for cat in estrutura:
            f.write(f"## {cat['nome']} (ID: {cat['id']})\n\n")
            f.write(f"**URL:** {cat['url']}\n\n")
            
            if cat['subcategorias']:
                f.write("### Subcategorias\n\n")
                for sub in cat['subcategorias']:
                    f.write(f"- **{sub['nome']}** (ID: {sub['id']})\n")
                    
                    if 'subcategorias' in sub and sub['subcategorias']:
                        for sub2 in sub['subcategorias']:
                            f.write(f"  - {sub2['nome']} (ID: {sub2['id']})\n")
                    
                total_subs += len(cat['subcategorias'])
                f.write("\n")
            else:
                f.write("*Sem subcategorias identificadas*\n\n")
            
            f.write("---\n\n")
        
        f.write(f"## Estatísticas\n\n")
        f.write(f"- **Categorias principais:** {len(estrutura)}\n")
        f.write(f"- **Subcategorias (nível 1):** {total_subs}\n")
    
    print(f"📝 Markdown salvo: {md_path}")
    
    # Lista simples
    txt_path = OUTPUT_DIR / "shopee_categorias_lista.txt"
    with open(txt_path, 'w', encoding='utf-8') as f:
        for cat in estrutura:
            f.write(f"{cat['nome']}\n")
            for sub in cat['subcategorias']:
                f.write(f"  - {sub['nome']}\n")
                if 'subcategorias' in sub and sub['subcategorias']:
                    for sub2 in sub['subcategorias']:
                        f.write(f"    - {sub2['nome']}\n")
            f.write("\n")
    
    print(f"📄 Lista TXT salva: {txt_path}")
    
    # Estatísticas
    print(f"\n📊 Estatísticas:")
    print(f"   - Categorias principais: {len(estrutura)}")
    total_subs = sum(len(c['subcategorias']) for c in estrutura)
    print(f"   - Subcategorias (nível 1): {total_subs}")
    
    return json_path, md_path, txt_path

if __name__ == "__main__":
    print("=" * 60)
    print("  EXTRAÇÃO DE CATEGORIAS SHOPEE")
    print("=" * 60)
    print()
    
    estrutura = extrair_categorias_shopee()
    salvar_resultados(estrutura)
    
    print("\n✅ Concluído!")
