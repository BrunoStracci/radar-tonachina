#!/usr/bin/env python3
"""
Extrai categorias únicas do CSV e gera relatório
Remove duplicatas e mostra estatísticas reais
"""

import csv
from pathlib import Path
from collections import Counter

CSV_PATH = Path("dados/shopee_categorias.csv")
OUTPUT_PATH = Path("dados/shopee_categorias_UNICAS.csv")


def processar():
    print("=" * 70)
    print("PROCESSANDO CATEGORIAS SHOPEE - REMOVENDO DUPLICATAS")
    print("=" * 70)
    
    # Lê todas as linhas
    linhas = []
    with open(CSV_PATH, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            linhas.append(row)
    
    print(f"\n[INFO] Total de linhas no arquivo: {len(linhas)}")
    
    # Remove duplicatas (mesma categoria, subcategoria, nivel3, nivel4, nivel5, id)
    vistas = set()
    unicas = []
    
    for l in linhas:
        chave = (l['CATEGORIA'], l['SUBCATEGORIA'], l['3O_NIVEL'], 
                l['4O_NIVEL'], l['5O_NIVEL'], l['ID_CATEGORIA'])
        if chave not in vistas:
            vistas.add(chave)
            unicas.append(l)
    
    print(f"[INFO] Linhas únicas: {len(unicas)}")
    print(f"[INFO] Duplicatas removidas: {len(linhas) - len(unicas)}")
    
    # Conta categorias
    cats = Counter(l['CATEGORIA'] for l in unicas)
    subcats = Counter(l['SUBCATEGORIA'] for l in unicas if l['SUBCATEGORIA'])
    
    print(f"\n[ESTATISTICAS]")
    print(f"  Categorias principais: {len(cats)}")
    print(f"  Subcategorias: {len(subcats)}")
    
    print(f"\n[CATEGORIAS PRINCIPAIS]")
    for cat, count in cats.most_common():
        print(f"  - {cat}: {count} itens")
    
    # Salva CSV sem duplicatas
    with open(OUTPUT_PATH, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA'])
        for l in unicas:
            writer.writerow([l['CATEGORIA'], l['SUBCATEGORIA'], l['3O_NIVEL'], 
                           l['4O_NIVEL'], l['5O_NIVEL'], l['ID_CATEGORIA']])
    
    print(f"\n[OK] CSV sem duplicatas salvo: {OUTPUT_PATH}")
    print(f"   Total: {len(unicas)} categorias únicas")
    
    # Mostra alguns exemplos
    print(f"\n[EXEMPLOS]")
    for l in unicas[:10]:
        hierarquia = ' > '.join(filter(None, [l['CATEGORIA'], l['SUBCATEGORIA'], 
                                              l['3O_NIVEL'], l['4O_NIVEL'], l['5O_NIVEL']]))
        print(f"  ID {l['ID_CATEGORIA']}: {hierarquia}")


if __name__ == "__main__":
    processar()
