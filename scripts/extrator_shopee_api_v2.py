#!/usr/bin/env python3
"""
Extrator de Categorias Shopee via API
Tenta usar a API pública para obter todas as categorias de uma vez
"""

import requests
import json
import csv
from pathlib import Path
from typing import List, Dict
from dataclasses import dataclass, asdict

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


@dataclass
class Categoria:
    categoria_id: str
    nome: str
    nivel: int
    pai_id: str = ""
    

def extrair_via_api():
    """Extrai categorias via API pública da Shopee"""
    print("=" * 70)
    print("EXTRATOR DE CATEGORIAS SHOPEE - VIA API")
    print("=" * 70)
    
    # Tenta diferentes endpoints
    endpoints = [
        "https://shopee.com.br/api/v4/product/get_category_tree",
        "https://shopee.com.br/api/v4/pages/get_category_tree",
        "https://seller.shopee.com.br/api/v3/category/get_category_list",
    ]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json',
        'Referer': 'https://shopee.com.br/'
    }
    
    for endpoint in endpoints:
        print(f"\n[INFO] Tentando: {endpoint}")
        
        try:
            response = requests.get(endpoint, headers=headers, timeout=30)
            print(f"  Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                # Salva resposta para análise
                debug_path = OUTPUT_DIR / "api_response_debug.json"
                with open(debug_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                print(f"  Resposta salva em: {debug_path}")
                
                # Processa dados
                categorias = []
                if 'data' in data:
                    if 'category_list' in data['data']:
                        cats = data['data']['category_list']
                        print(f"  Encontradas: {len(cats)} categorias principais")
                        
                        for cat in cats:
                            processar_categoria(cat, [], categorias)
                        
                        salvar_csv(categorias)
                        return True
                        
        except Exception as e:
            print(f"  [ERRO] {e}")
    
    print("\n[ERRO] Nenhum endpoint funcionou")
    return False


def processar_categoria(cat: Dict, caminho: List, resultado: List):
    """Processa categoria recursivamente"""
    cat_id = str(cat.get('catid', ''))
    nome = cat.get('name', '')
    
    if not nome:
        return
    
    novo_caminho = caminho + [{'id': cat_id, 'nome': nome}]
    
    # Se tem filhos, processa recursivamente
    children = cat.get('children', [])
    if children:
        for child in children:
            processar_categoria(child, novo_caminho, resultado)
    else:
        # É uma folha - cria registro nivelado
        item = {}
        for i, c in enumerate(novo_caminho):
            if i == 0:
                item['categoria'] = c['nome']
                item['categoria_id'] = c['id']
            elif i == 1:
                item['subcategoria'] = c['nome']
                item['subcategoria_id'] = c['id']
            elif i == 2:
                item['nivel3'] = c['nome']
                item['nivel3_id'] = c['id']
            elif i == 3:
                item['nivel4'] = c['nome']
                item['nivel4_id'] = c['id']
            elif i == 4:
                item['nivel5'] = c['nome']
                item['nivel5_id'] = c['id']
        
        resultado.append(item)


def salvar_csv(categorias: List[Dict]):
    """Salva CSV nivelado"""
    if not categorias:
        return
    
    output_path = OUTPUT_DIR / "shopee_categorias_API.csv"
    
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 'ID_CATEGORIA'])
        
        for c in categorias:
            writer.writerow([
                c.get('categoria', ''),
                c.get('subcategoria', ''),
                c.get('nivel3', ''),
                c.get('nivel4', ''),
                c.get('nivel5', ''),
                c.get('categoria_id', '')
            ])
    
    print(f"\n[OK] CSV salvo: {output_path}")
    print(f"   Total: {len(categorias)} categorias")
    
    # Estatísticas
    cats = set(c.get('categoria') for c in categorias if c.get('categoria'))
    print(f"   Categorias principais: {len(cats)}")


if __name__ == "__main__":
    extrair_via_api()
