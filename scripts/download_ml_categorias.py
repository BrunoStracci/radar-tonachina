#!/usr/bin/env python3
"""
Download do dump oficial de categorias do Mercado Livre
"""
import requests
import gzip
import json
from pathlib import Path

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)

URL = "https://api.mercadolibre.com/sites/MLB/categories/all"

print("🌐 Baixando dump oficial de categorias do Mercado Livre...")
print(f"URL: {URL}")

try:
    # Download
    headers = {
        'Accept-Encoding': 'gzip',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    response = requests.get(URL, headers=headers, timeout=60)
    response.raise_for_status()
    
    print(f"✅ Download concluído: {len(response.content)} bytes")
    
    # Salvar arquivo comprimido
    gz_path = OUTPUT_DIR / "ml_categorias_dump.json.gz"
    with open(gz_path, 'wb') as f:
        f.write(response.content)
    print(f"💾 Arquivo salvo: {gz_path}")
    
    # Tentar carregar como JSON direto (pode vir descomprimido)
    print("🗜️  Tentando carregar JSON...")
    json_path = OUTPUT_DIR / "ml_categorias_completo.json"
    
    try:
        # Primeiro tentar como gzip
        with gzip.open(gz_path, 'rt', encoding='utf-8') as f:
            data = json.load(f)
    except:
        # Se falhar, tentar como JSON direto
        with open(gz_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        # Renomear para .json
        gz_path.rename(json_path)
    else:
        # Salvar JSON descomprimido
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"💾 JSON salvo: {json_path}")
    
    # Analisar estrutura
    print("\n📊 Análise da estrutura:")
    if isinstance(data, list):
        print(f"   - Tipo: Lista de {len(data)} categorias")
        if len(data) > 0:
            print(f"   - Exemplo: {data[0]}")
    elif isinstance(data, dict):
        print(f"   - Tipo: Dicionário com chaves: {list(data.keys())}")
        if 'categories' in data:
            print(f"   - Total de categorias: {len(data['categories'])}")
    
    # Criar documentação
    print("\n📝 Criando documentação...")
    md_path = OUTPUT_DIR / "ml_categorias_completo.md"
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write("# Categorias Mercado Livre Brasil - Dump Oficial\n\n")
        f.write(f"> Data: 2026-03-30\n")
        f.write(f"> Fonte: API Mercado Libre (dump oficial)\n\n")
        
        if isinstance(data, list):
            f.write(f"## Total: {len(data)} categorias\n\n")
            for cat in data[:50]:  # Primeiras 50
                f.write(f"- **{cat.get('name', 'N/A')}** (ID: `{cat.get('id', 'N/A')}`)\n")
                if 'children' in cat:
                    for child in cat['children']:
                        f.write(f"  - {child.get('name', 'N/A')} (`{child.get('id', 'N/A')}`)\n")
        elif isinstance(data, dict) and 'categories' in data:
            cats = data['categories']
            f.write(f"## Total: {len(cats)} categorias\n\n")
            for cat in cats[:50]:
                f.write(f"- **{cat.get('name', 'N/A')}** (ID: `{cat.get('id', 'N/A')}`)\n")
    
    print(f"📝 Markdown salvo: {md_path}")
    print("\n✅ Concluído!")
    
except Exception as e:
    print(f"❌ Erro: {e}")
    import traceback
    traceback.print_exc()
