"""
Script para gerar embeddings de categorias Shopee e Mercado Livre
Pré-computa embeddings para acelerar categorização
"""

import json
import numpy as np
from pathlib import Path
from typing import List, Dict
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.config.mapeamento_categorias import GerenciadorCategorias

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    print("ERRO: sentence-transformers não instalado")
    print("Execute: pip install sentence-transformers")
    sys.exit(1)


def gerar_embeddings_shopee():
    """Gera embeddings para todas as categorias Shopee"""
    print("=" * 70)
    print("GERADOR DE EMBEDDINGS - CATEGORIAS SHOPEE")
    print("=" * 70)
    
    # Carrega gerenciador
    gerenciador = GerenciadorCategorias()
    categorias = gerenciador.obter_categorias_shopee_para_embedding()
    
    print(f"\n[INFO] Total de categorias Shopee: {len(categorias)}")
    
    # Carrega modelo
    print("\n[INFO] Carregando modelo Sentence Transformer...")
    modelo = SentenceTransformer('paraphrase-multilingual-mpnet-base-v2')
    
    # Gera embeddings
    print("\n[INFO] Gerando embeddings...")
    textos = [cat['texto_embedding'] for cat in categorias]
    embeddings = modelo.encode(textos, convert_to_numpy=True, show_progress_bar=True)
    
    # Salva embeddings
    output = {
        'modelo': 'paraphrase-multilingual-mpnet-base-v2',
        'dimensoes': 384,
        'total_categorias': len(categorias),
        'categorias': []
    }
    
    for i, cat in enumerate(categorias):
        output['categorias'].append({
            'id': cat['id'],
            'nome': cat['nome'],
            'hierarquia': cat['hierarquia'],
            'categoria': cat['categoria'],
            'subcategoria': cat['subcategoria'],
            'nivel3': cat['nivel3'],
            'nivel4': cat['nivel4'],
            'nivel5': cat['nivel5'],
            'texto': cat['texto_embedding'],
            'embedding': embeddings[i].tolist()
        })
    
    # Salva arquivo
    output_path = ROOT_DIR / "dados" / "shopee_categorias_embeddings.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\n[OK] Embeddings salvos: {output_path}")
    print(f"   Total: {len(categorias)} categorias")
    print(f"   Dimensões: 384")
    
    # Estatísticas
    print("\n[ESTATÍSTICAS]")
    cats_principais = set(c['categoria'] for c in categorias if c['categoria'])
    print(f"  Categorias principais: {len(cats_principais)}")
    
    return output


def gerar_embeddings_ml():
    """Gera embeddings para categorias Mercado Livre (top 1000)"""
    print("\n" + "=" * 70)
    print("GERADOR DE EMBEDDINGS - CATEGORIAS MERCADO LIVRE")
    print("=" * 70)
    
    # Carrega gerenciador
    gerenciador = GerenciadorCategorias()
    categorias = gerenciador.obter_categorias_ml_para_embedding()
    
    # Limita a 1000 categorias mais relevantes (para não sobrecarregar)
    categorias = categorias[:1000]
    
    print(f"\n[INFO] Total de categorias ML: {len(categorias)}")
    
    # Carrega modelo
    print("\n[INFO] Carregando modelo Sentence Transformer...")
    modelo = SentenceTransformer('paraphrase-multilingual-mpnet-base-v2')
    
    # Gera embeddings
    print("\n[INFO] Gerando embeddings...")
    textos = [cat['texto_embedding'] for cat in categorias]
    embeddings = modelo.encode(textos, convert_to_numpy=True, show_progress_bar=True)
    
    # Salva embeddings
    output = {
        'modelo': 'paraphrase-multilingual-mpnet-base-v2',
        'dimensoes': 384,
        'total_categorias': len(categorias),
        'categorias': []
    }
    
    for i, cat in enumerate(categorias):
        output['categorias'].append({
            'id': cat['id'],
            'nome': cat['nome'],
            'path': cat['path'],
            'texto': cat['texto_embedding'],
            'embedding': embeddings[i].tolist()
        })
    
    # Salva arquivo
    output_path = ROOT_DIR / "dados" / "ml_categorias_embeddings.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\n[OK] Embeddings salvos: {output_path}")
    print(f"   Total: {len(categorias)} categorias")
    print(f"   Dimensões: 384")
    
    return output


if __name__ == "__main__":
    print("\n🚀 INICIANDO GERAÇÃO DE EMBEDDINGS\n")
    
    # Gera embeddings Shopee
    embeddings_shopee = gerar_embeddings_shopee()
    
    # Gera embeddings ML
    embeddings_ml = gerar_embeddings_ml()
    
    print("\n" + "=" * 70)
    print("✅ GERAÇÃO CONCLUÍDA")
    print("=" * 70)
    print(f"\nShopee: {embeddings_shopee['total_categorias']} categorias")
    print(f"Mercado Livre: {embeddings_ml['total_categorias']} categorias")
    print("\nArquivos gerados:")
    print("  - dados/shopee_categorias_embeddings.json")
    print("  - dados/ml_categorias_embeddings.json")
    print("\n✅ Pronto para categorização automática!")
