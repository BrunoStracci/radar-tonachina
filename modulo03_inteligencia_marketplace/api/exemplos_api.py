"""
Exemplos de Uso da API REST

Demonstra como consumir a API de consolidação de fornecedores
"""

import requests
import json
from typing import Dict, Any

# URL base da API
BASE_URL = "http://localhost:8000"


def exemplo_1_consolidar_fornecedores():
    """Exemplo 1: Consolidar dados de fornecedores"""
    print("\n" + "=" * 80)
    print("EXEMPLO 1: CONSOLIDAR FORNECEDORES")
    print("=" * 80)
    
    url = f"{BASE_URL}/consolidar"
    
    payload = {
        "arquivos": [
            {
                "caminho": "C:/Users/bruno/CascadeProjects/radar_tonachina/modulo02_motor_de_busca/dados/planilhas/emilar/fornecedor_emilar_2026-03-30_214915.csv",
                "fornecedor": "emilar"
            }
        ],
        "categorizar": True,
        "indexar": True,
        "usar_cache": True
    }
    
    print(f"\nPOST {url}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    response = requests.post(url, json=payload)
    
    if response.status_code == 200:
        resultado = response.json()
        print(f"\n✓ Sucesso!")
        print(f"Estatísticas: {json.dumps(resultado['estatisticas'], indent=2)}")
    else:
        print(f"\n❌ Erro: {response.status_code}")
        print(response.text)


def exemplo_2_buscar_produtos():
    """Exemplo 2: Busca semântica de produtos"""
    print("\n" + "=" * 80)
    print("EXEMPLO 2: BUSCA SEMÂNTICA")
    print("=" * 80)
    
    url = f"{BASE_URL}/buscar"
    
    payload = {
        "query": "garrafa térmica inox",
        "n_resultados": 5,
        "preco_max": 50.0
    }
    
    print(f"\nPOST {url}")
    print(f"Query: {payload['query']}")
    
    response = requests.post(url, json=payload)
    
    if response.status_code == 200:
        resultado = response.json()
        print(f"\n✓ Encontrados {resultado['total_resultados']} produtos")
        
        for i, produto in enumerate(resultado['resultados'][:3], 1):
            print(f"\n{i}. {produto['metadados']['titulo'][:60]}...")
            print(f"   Preço: R$ {produto['metadados']['preco']:.2f}")
            print(f"   Similaridade: {produto['similaridade']:.1f}%")
    else:
        print(f"\n❌ Erro: {response.status_code}")


def exemplo_3_matching_marketplace():
    """Exemplo 3: Matching com produto do marketplace"""
    print("\n" + "=" * 80)
    print("EXEMPLO 3: MATCHING COM MARKETPLACE")
    print("=" * 80)
    
    url = f"{BASE_URL}/matching"
    
    # Simula produto encontrado na Shopee
    payload = {
        "titulo_produto": "Garrafa Térmica Inox 1 Litro com Tampa Rosca",
        "preco_marketplace": 45.90,
        "marketplace": "shopee",
        "margem_minima": 0.4,  # 40% de margem mínima
        "n_resultados": 10
    }
    
    print(f"\nPOST {url}")
    print(f"Produto Shopee: {payload['titulo_produto']}")
    print(f"Preço Shopee: R$ {payload['preco_marketplace']:.2f}")
    print(f"Margem mínima: {payload['margem_minima']*100:.0f}%")
    
    response = requests.post(url, json=payload)
    
    if response.status_code == 200:
        candidatos = response.json()
        print(f"\n✓ Encontrados {len(candidatos)} candidatos")
        
        for i, candidato in enumerate(candidatos[:5], 1):
            print(f"\n{i}. {candidato['titulo'][:60]}...")
            print(f"   Fornecedor: {candidato['fornecedor']}")
            print(f"   Preço fornecedor: R$ {candidato['preco_fornecedor']:.2f}")
            print(f"   Margem: {candidato['margem_pct']:.1f}%")
            print(f"   Similaridade: {candidato['similaridade_pct']:.1f}%")
            print(f"   Score final: {candidato['score_final']:.1f}")
    else:
        print(f"\n❌ Erro: {response.status_code}")


def exemplo_4_listar_produtos():
    """Exemplo 4: Listar produtos consolidados"""
    print("\n" + "=" * 80)
    print("EXEMPLO 4: LISTAR PRODUTOS")
    print("=" * 80)
    
    url = f"{BASE_URL}/produtos"
    
    params = {
        "fornecedor": "emilar",
        "limite": 10
    }
    
    print(f"\nGET {url}")
    print(f"Filtros: {params}")
    
    response = requests.get(url, params=params)
    
    if response.status_code == 200:
        produtos = response.json()
        print(f"\n✓ Encontrados {len(produtos)} produtos")
        
        for i, produto in enumerate(produtos[:5], 1):
            print(f"\n{i}. {produto['titulo'][:60]}...")
            print(f"   Fornecedor: {produto['fornecedor']}")
            print(f"   Preço: R$ {produto['preco']:.2f}")
            print(f"   SKU: {produto['sku']}")
            print(f"   Categoria Shopee: {produto['categoria_shopee'] or 'N/A'}")
    else:
        print(f"\n❌ Erro: {response.status_code}")


def exemplo_5_estatisticas():
    """Exemplo 5: Obter estatísticas do sistema"""
    print("\n" + "=" * 80)
    print("EXEMPLO 5: ESTATÍSTICAS DO SISTEMA")
    print("=" * 80)
    
    url = f"{BASE_URL}/estatisticas"
    
    print(f"\nGET {url}")
    
    response = requests.get(url)
    
    if response.status_code == 200:
        stats = response.json()
        
        print("\n📊 Estatísticas:")
        
        if 'produtos' in stats:
            print(f"\nProdutos:")
            print(f"  Total: {stats['produtos'].get('total_produtos', 0)}")
            print(f"  Com EAN: {stats['produtos'].get('com_ean', 0)}")
            print(f"  Com imagem: {stats['produtos'].get('com_imagem', 0)}")
            print(f"  Preço médio: R$ {stats['produtos'].get('preco_medio', 0):.2f}")
        
        if 'database_vetorial' in stats:
            print(f"\nDatabase Vetorial:")
            print(f"  Produtos indexados: {stats['database_vetorial'].get('total_produtos_texto', 0)}")
            print(f"  Com embeddings de imagem: {stats['database_vetorial'].get('total_produtos_imagem', 0)}")
        
        if 'cache_embeddings' in stats:
            print(f"\nCache de Embeddings:")
            print(f"  Total embeddings: {stats['cache_embeddings'].get('total_embeddings_texto', 0)}")
            print(f"  Cache hits: {stats['cache_embeddings'].get('cache_hits', 0)}")
            print(f"  Taxa de hit: {stats['cache_embeddings'].get('taxa_hit_pct', 0):.1f}%")
    else:
        print(f"\n❌ Erro: {response.status_code}")


def exemplo_6_invalidar_cache():
    """Exemplo 6: Invalidar cache de embeddings"""
    print("\n" + "=" * 80)
    print("EXEMPLO 6: INVALIDAR CACHE")
    print("=" * 80)
    
    url = f"{BASE_URL}/cache/invalidar"
    
    # Invalida cache de um fornecedor
    params = {"fornecedor": "emilar"}
    
    print(f"\nPOST {url}")
    print(f"Invalidando fornecedor: {params['fornecedor']}")
    
    response = requests.post(url, params=params)
    
    if response.status_code == 200:
        resultado = response.json()
        print(f"\n✓ Cache invalidado: {resultado}")
    else:
        print(f"\n❌ Erro: {response.status_code}")


def exemplo_7_health_check():
    """Exemplo 7: Health check da API"""
    print("\n" + "=" * 80)
    print("EXEMPLO 7: HEALTH CHECK")
    print("=" * 80)
    
    url = f"{BASE_URL}/health"
    
    print(f"\nGET {url}")
    
    response = requests.get(url)
    
    if response.status_code == 200:
        health = response.json()
        print(f"\n✓ Status: {health['status']}")
        print(f"Componentes:")
        for componente, status in health['componentes'].items():
            print(f"  {componente}: {'✓' if status else '✗'}")
    else:
        print(f"\n❌ Erro: {response.status_code}")


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    EXEMPLOS DE USO DA API REST                               ║
╚══════════════════════════════════════════════════════════════════════════════╝

Certifique-se de que a API está rodando:
  python api/main.py

Ou:
  uvicorn api.main:app --reload
    """)
    
    try:
        # Verifica se API está online
        response = requests.get(f"{BASE_URL}/health", timeout=2)
        if response.status_code != 200:
            print("⚠️  API não está respondendo corretamente")
            exit(1)
    except requests.exceptions.RequestException:
        print("❌ API não está rodando!")
        print("Execute: python api/main.py")
        exit(1)
    
    # Executa exemplos
    exemplo_7_health_check()
    exemplo_5_estatisticas()
    exemplo_4_listar_produtos()
    exemplo_2_buscar_produtos()
    exemplo_3_matching_marketplace()
    # exemplo_1_consolidar_fornecedores()  # Descomente para testar consolidação
    # exemplo_6_invalidar_cache()  # Descomente para testar invalidação
    
    print("\n" + "✅ " * 40)
    print("EXEMPLOS CONCLUÍDOS!")
    print("✅ " * 40)
