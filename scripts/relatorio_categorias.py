#!/usr/bin/env python3
"""
Gera relatório estatístico das categorias Shopee extraídas
"""

import csv
from pathlib import Path
from collections import Counter

CSV_PATH = Path("dados/shopee_categorias_busca.csv")


def gerar_relatorio():
    print("=" * 70)
    print("RELATÓRIO ESTATÍSTICO - CATEGORIAS SHOPEE")
    print("=" * 70)
    
    # Lê dados
    categorias = []
    with open(CSV_PATH, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            categorias.append(row)
    
    print(f"\n[TOTAL]")
    print(f"  Categorias extraídas: {len(categorias)}")
    
    # Conta categorias principais
    cats_principais = Counter(c['CATEGORIA'] for c in categorias)
    
    print(f"\n[CATEGORIAS PRINCIPAIS - TOP 20]")
    for cat, count in cats_principais.most_common(20):
        print(f"  {cat}: {count}")
    
    # Estatísticas de níveis
    com_nivel3 = sum(1 for c in categorias if c['3O_NIVEL'] and c['3O_NIVEL'] != '-')
    com_nivel4 = sum(1 for c in categorias if c['4O_NIVEL'] and c['4O_NIVEL'] != '-')
    com_nivel5 = sum(1 for c in categorias if c['5O_NIVEL'] and c['5O_NIVEL'] != '-')
    
    print(f"\n[PROFUNDIDADE DA HIERARQUIA]")
    print(f"  Com 3º nível: {com_nivel3} ({100*com_nivel3//len(categorias)}%)")
    print(f"  Com 4º nível: {com_nivel4} ({100*com_nivel4//len(categorias)}%)")
    print(f"  Com 5º nível: {com_nivel5} ({100*com_nivel5//len(categorias)}%)")
    
    # Range de IDs
    ids = [int(c['ID_CATEGORIA']) for c in categorias if c['ID_CATEGORIA'].isdigit()]
    print(f"\n[IDS DE CATEGORIAS]")
    print(f"  Menor ID: {min(ids)}")
    print(f"  Maior ID: {max(ids)}")
    print(f"  Total IDs únicos: {len(set(ids))}")
    
    # Exemplos
    print(f"\n[EXEMPLOS DE CATEGORIAS]")
    for i, c in enumerate(categorias[:10]):
        hierarquia = ' > '.join(filter(None, [
            c['CATEGORIA'], 
            c['SUBCATEGORIA'],
            c['3O_NIVEL'] if c['3O_NIVEL'] != '-' else None,
            c['4O_NIVEL'] if c['4O_NIVEL'] != '-' else None,
            c['5O_NIVEL'] if c['5O_NIVEL'] != '-' else None
        ]))
        print(f"  {i+1}. ID {c['ID_CATEGORIA']}: {hierarquia}")
    
    print(f"\n{'='*70}")
    print(f"Arquivo: {CSV_PATH}")
    print(f"{'='*70}")


if __name__ == "__main__":
    gerar_relatorio()
