#!/usr/bin/env python3
"""
Processar dump de categorias do Mercado Livre
Gera documentação organizada da hierarquia completa
"""
import json
from pathlib import Path
from collections import defaultdict

INPUT_FILE = Path("dados/ml_categorias_completo.json")
OUTPUT_DIR = Path("dados")

def processar_categorias():
    print("📂 Carregando dump de categorias...")
    
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"✅ Total de categorias carregadas: {len(data)}")
    
    # Estruturar em árvore
    categorias = {}
    raizes = []
    
    for cat_id, cat_data in data.items():
        categorias[cat_id] = {
            'id': cat_id,
            'nome': cat_data.get('name', 'N/A'),
            'pai': None,
            'filhos': [],
            'nivel': 0,
            'total_itens': cat_data.get('total_items_in_this_category', 0),
            'url': f"https://www.mercadolivre.com.br/c/{cat_id}"
        }
    
    # Determinar relacionamentos
    for cat_id, cat_data in data.items():
        path_root = cat_data.get('path_from_root', [])
        children = cat_data.get('children_categories', [])
        
        # Definir nível baseado no path_from_root
        if path_root:
            categorias[cat_id]['nivel'] = len(path_root) - 1
            if len(path_root) > 1:
                pai_id = path_root[-2]['id']
                categorias[cat_id]['pai'] = pai_id
                if pai_id in categorias:
                    categorias[pai_id]['filhos'].append(cat_id)
        else:
            raizes.append(cat_id)
        
        # Adicionar filhos
        for child in children:
            child_id = child['id']
            if child_id in categorias:
                if child_id not in categorias[cat_id]['filhos']:
                    categorias[cat_id]['filhos'].append(child_id)
                categorias[child_id]['pai'] = cat_id
    
    # Encontrar raízes reais (nível 0)
    raizes = [cid for cid, c in categorias.items() if c['nivel'] == 0]
    
    print(f"📊 Categorias raiz (nível 0): {len(raizes)}")
    
    # Estatísticas
    niveis = defaultdict(int)
    for cat in categorias.values():
        niveis[cat['nivel']] += 1
    
    print("\n📈 Distribuição por nível:")
    for nivel in sorted(niveis.keys())[:10]:
        print(f"   Nível {nivel}: {niveis[nivel]} categorias")
    
    # Gerar documentação
    print("\n📝 Gerando documentação...")
    
    # Markdown hierárquico
    md_path = OUTPUT_DIR / "ml_categorias_hierarquia.md"
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write("# Mercado Livre Brasil - Hierarquia Completa de Categorias\n\n")
        f.write(f"> Data: 2026-03-30\n")
        f.write(f"> Total de categorias: {len(categorias)}\n")
        f.write(f"> Categorias raiz: {len(raizes)}\n\n")
        f.write("## Estatísticas\n\n")
        for nivel in sorted(niveis.keys())[:10]:
            f.write(f"- Nível {nivel}: {niveis[nivel]} categorias\n")
        f.write("\n---\n\n")
        
        # Escrever árvore
        f.write("## Estrutura Hierárquica\n\n")
        
        # Ordenar raízes por nome
        raizes_ordenadas = sorted(raizes, key=lambda x: categorias[x]['nome'])
        
        for raiz_id in raizes_ordenadas[:35]:  # Primeiras 35 raízes
            escrever_categoria_recursivo(f, categorias, raiz_id, nivel=1)
    
    print(f"💾 Markdown salvo: {md_path}")
    
    # Lista simples
    txt_path = OUTPUT_DIR / "ml_categorias_lista_completa.txt"
    with open(txt_path, 'w', encoding='utf-8') as f:
        for raiz_id in sorted(raizes, key=lambda x: categorias[x]['nome']):
            cat = categorias[raiz_id]
            f.write(f"{cat['nome']} ({cat['id']})\n")
            for filho_id in sorted(cat['filhos']):
                filho = categorias[filho_id]
                f.write(f"  - {filho['nome']} ({filho['id']})\n")
                for neto_id in sorted(filho['filhos']):
                    neto = categorias[neto_id]
                    f.write(f"    - {neto['nome']} ({neto['id']})\n")
            f.write("\n")
    
    print(f"📄 Lista salva: {txt_path}")
    
    # Resumo das principais categorias
    print("\n🏆 Top 15 Categorias Raiz:")
    for raiz_id in raizes_ordenadas[:15]:
        cat = categorias[raiz_id]
        print(f"   - {cat['nome']}: {len(cat['filhos'])} subcategorias")
    
    print("\n✅ Processamento concluído!")
    return categorias

def escrever_categoria_recursivo(f, categorias, cat_id, nivel=1, max_nivel=4):
    """Escreve categoria recursivamente no markdown"""
    if nivel > max_nivel:
        return
    
    cat = categorias.get(cat_id)
    if not cat:
        return
    
    prefix = "  " * (nivel - 1)
    hashes = "#" * (nivel + 1)
    
    f.write(f"{prefix}{hashes} {cat['nome']}\n\n")
    f.write(f"{prefix}**ID:** `{cat['id']}` | **Itens:** {cat['total_itens']:,}\n\n")
    
    if cat['filhos'] and nivel < max_nivel:
        for filho_id in sorted(cat['filhos'], key=lambda x: categorias.get(x, {}).get('nome', ''))[:15]:
            escrever_categoria_recursivo(f, categorias, filho_id, nivel + 1, max_nivel)

if __name__ == "__main__":
    processar_categorias()
