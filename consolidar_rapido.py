"""Consolidacao simples sem ML - apenas junta CSVs dos fornecedores"""
import sys
import csv
import json
from pathlib import Path
from datetime import datetime

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

print("="*60)
print("CONSOLIDACAO SIMPLES DE FORNECEDORES")
print("="*60)

# Encontrar arquivos CSV disponiveis
csvs = []
fornecedores = ["emilar", "clink", "zeinimport", "utimix"]

for forn in fornecedores:
    pasta = ROOT_DIR / f"modulo02_motor_de_busca/dados/planilhas/{forn}"
    if pasta.exists():
        arquivos = list(pasta.glob("fornecedor_*.csv"))
        if arquivos:
            # Pega o mais recente
            arquivo = max(arquivos, key=lambda x: x.stat().st_mtime)
            csvs.append((arquivo, forn))
            print(f"✓ {forn}: {arquivo.name}")

if not csvs:
    print("Nenhum CSV encontrado!")
    sys.exit(1)

# Consolidar
produtos = []
for csv_path, fornecedor in csvs:
    print(f"\nProcessando {fornecedor}...")
    delimiter = ';' if fornecedor == 'emilar' else ','
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        for row in reader:
            # Adiciona metadados
            row['_fornecedor'] = fornecedor
            row['_fonte'] = str(csv_path)
            produtos.append(row)
    
    print(f"  {len([p for p in produtos if p['_fornecedor'] == fornecedor])} produtos")

print(f"\n{'='*60}")
print(f"TOTAL CONSOLIDADO: {len(produtos)} produtos")
print(f"{'='*60}")

# Exportar JSON
json_path = ROOT_DIR / "dados/produtos_unificados.json"
json_path.parent.mkdir(parents=True, exist_ok=True)

# Converter para formato serializavel
dados_export = []
for p in produtos:
    # Remove campos internos para exportacao limpa
    p_clean = {k: v for k, v in p.items() if not k.startswith('_')}
    p_clean['fornecedor'] = p['_fornecedor']
    dados_export.append(p_clean)

with open(json_path, 'w', encoding='utf-8') as f:
    json.dump(dados_export, f, ensure_ascii=False, indent=2)

print(f"✓ JSON exportado: {json_path}")

# Exportar CSV unificado
if produtos:
    csv_path = ROOT_DIR / "dados/produtos_unificados.csv"
    
    # Coletar todas as colunas
    todas_cols = set()
    for p in produtos:
        todas_cols.update(p.keys())
    
    # Ordenar: campos principais primeiro, depois o resto
    principais = ['codigo', 'titulo', 'preco', 'categoria', 'fornecedor', 'imagem', 'url']
    cols = [c for c in principais if c in todas_cols]
    cols += sorted([c for c in todas_cols if c not in principais and not c.startswith('_')])
    
    with open(csv_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        for p in produtos:
            row = {k: p.get(k, '') for k in cols}
            writer.writerow(row)
    
    print(f"✓ CSV exportado: {csv_path}")

print("\n" + "="*60)
print("CONSOLIDACAO CONCLUIDA!")
print("="*60)
print(f"Arquivos gerados em: {ROOT_DIR / 'dados/'}")
