#!/usr/bin/env python3
"""
Extrator Shopee via API endpoints conhecidos
Tenta múltiplos endpoints da API Shopee
"""
import requests
import json
from pathlib import Path

OUTPUT_DIR = Path("dados")
BASE_URL = "https://shopee.com.br"

def tentar_endpoints():
    """Tenta múltiplos endpoints da API Shopee"""
    
    endpoints = [
        "https://shopee.com.br/api/v4/pages/get_category_tree",
        "https://shopee.com.br/api/v2/category_list/get",
        "https://shopee.com.br/api/v4/category/get_categories",
        "https://shopee.com.br/api/v2/category/get_category_list",
    ]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json',
        'Accept-Language': 'pt-BR,pt;q=0.9',
        'Referer': 'https://shopee.com.br/',
        'X-Requested-With': 'XMLHttpRequest',
        'af-ac-enc-dat': '',  # Header específico da Shopee
    }
    
    for endpoint in endpoints:
        try:
            print(f"\n🌐 Tentando: {endpoint}")
            response = requests.get(endpoint, headers=headers, timeout=30)
            print(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Sucesso!")
                print(f"   Chaves: {list(data.keys())[:5]}")
                return data
            
        except Exception as e:
            print(f"   ❌ Erro: {str(e)[:60]}")
            continue
    
    return None

def extrair_categorias_morto():
    """
    Extrai categorias do Shopee Morto (site de sellers)
    Que tem estrutura diferente e mais acessível
    """
    print("\n🔄 Tentando Shopee Morto (Seller Center)...")
    
    # Endpoint alternativo do seller center
    url = "https://seller.shopee.com.br/api/v3/category/get_category_list"
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
            'Accept': 'application/json',
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    
    return None

def main():
    print("=" * 60)
    print("  EXTRATOR SHOPEE - TENTATIVA VIA API")
    print("=" * 60)
    
    # Tentar endpoints principais
    data = tentar_endpoints()
    
    if data:
        print("\n✅ Dados obtidos!")
        print(f"Estrutura: {json.dumps(data, indent=2)[:500]}")
        
        # Salvar
        json_path = OUTPUT_DIR / "shopee_api_raw.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"\n💾 Salvo em: {json_path}")
        
    else:
        print("\n❌ Todos os endpoints falharam")
        print("A Shopee está bloqueando acessos automatizados")
        
        # Tentar seller center
        data_seller = extrair_categorias_morto()
        if data_seller:
            print("\n✅ Dados do Seller Center obtidos!")
            json_path = OUTPUT_DIR / "shopee_seller_api.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(data_seller, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
