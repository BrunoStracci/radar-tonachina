"""
Exemplo de Integração com API Shopee
Demonstra fluxo completo: autorização → busca de produtos → análise
"""

import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.adapters.marketplaces.shopee_auth import ShopeeAuth, TokenManager
from modulo03_inteligencia_marketplace.adapters.marketplaces.shopee_client import ShopeeAPIClient
from modulo03_inteligencia_marketplace.adapters.marketplaces.shopee_config import ShopeeConfig


def exemplo_fluxo_completo():
    """Exemplo completo de uso da API Shopee"""
    
    print("=" * 70)
    print("EXEMPLO DE INTEGRAÇÃO API SHOPEE")
    print("=" * 70)
    
    # ============ PASSO 1: CONFIGURAÇÃO ============
    print("\n1. CONFIGURAÇÃO")
    print("-" * 70)
    
    # Use credenciais do arquivo .env ou diretamente aqui
    PARTNER_ID = ShopeeConfig.PARTNER_ID or "1231053"  # Substitua pelo seu
    PARTNER_KEY = ShopeeConfig.PARTNER_KEY or "sua_partner_key_aqui"
    SHOP_ID = ShopeeConfig.SHOP_ID or "seu_shop_id_aqui"  # Será obtido após autorização
    BASE_URL = ShopeeConfig.TEST_URL  # Use TEST_URL para testes
    REDIRECT_URL = ShopeeConfig.REDIRECT_URL
    
    print(f"Partner ID: {PARTNER_ID}")
    print(f"Ambiente: {'Teste' if 'test' in BASE_URL else 'Produção'}")
    print(f"Base URL: {BASE_URL}")
    
    # ============ PASSO 2: AUTENTICAÇÃO ============
    print("\n2. AUTENTICAÇÃO OAUTH")
    print("-" * 70)
    
    auth = ShopeeAuth(
        partner_id=PARTNER_ID,
        partner_key=PARTNER_KEY,
        redirect_url=REDIRECT_URL,
        base_url=BASE_URL
    )
    
    # Gera URL de autorização
    auth_url = auth.generate_auth_url()
    print(f"\nPara autorizar sua loja, acesse:")
    print(f"{auth_url}")
    print(f"\nApós autorizar, copie o 'code' da URL de retorno.")
    
    # ============ PASSO 3: OBTER TOKENS ============
    print("\n3. OBTER ACCESS TOKEN")
    print("-" * 70)
    print("Após autorizar, execute:\n")
    print("```python")
    print("code = 'codigo_da_url_de_retorno'")
    print("access_token, refresh_token, expires_in = auth.get_access_token(shop_id, code)")
    print("```")
    
    # ============ PASSO 4: CLIENTE API ============
    print("\n4. USAR CLIENTE API")
    print("-" * 70)
    
    print("""
    # Cria gerenciador de tokens
    token_manager = TokenManager(auth, shop_id=SHOP_ID)
    token_manager.set_tokens(access_token, refresh_token, expires_in)
    
    # Cria cliente API
    client = ShopeeAPIClient(
        partner_id=PARTNER_ID,
        partner_key=PARTNER_KEY,
        shop_id=SHOP_ID,
        token_manager=token_manager,
        base_url=BASE_URL
    )
    """)
    
    # ============ EXEMPLOS DE USO ============
    print("\n5. EXEMPLOS DE CHAMADAS API")
    print("-" * 70)
    
    print("""
    # Buscar todos os produtos da loja
    produtos = client.get_all_products()
    print(f"Total de produtos: {len(produtos)}")
    
    # Buscar produtos específicos
    detalhes = client.get_product_detail([12345, 67890])
    
    # Buscar por palavra-chave
    resultados = client.search_products("nome_do_produto")
    
    # Obter informações da loja
    info_loja = client.get_shop_info()
    
    # Listar pedidos (últimos 30 dias)
    pedidos = client.get_order_list()
    """)
    
    # ============ INTEGRAÇÃO COM ARBITRAGEM ============
    print("\n6. INTEGRAÇÃO COM SISTEMA DE ARBITRAGEM")
    print("-" * 70)
    
    print("""
    # Busca produtos da Shopee para comparar com fornecedor
    produtos_shopee = client.search_products("Abridor de Garrafa")
    
    for produto in produtos_shopee.get('item', []):
        nome = produto.get('item_name')
        preco_shopee = float(produto.get('price', 0))
        
        # Compara com preço do fornecedor
        preco_fornecedor = 10.00  # Exemplo
        
        # Calcula margem
        from core.calculadora_margem import CalculadoraMargem
        calc = CalculadoraMargem(marketplace="shopee")
        margem = calc.calcular_margem_liquida(
            custo=preco_fornecedor,
            preco_venda=preco_shopee,
            cnpj=True
        )
        
        if margem >= 0.12:  # Margem mínima 12%
            print(f"✓ Oportunidade: {nome} - Margem: {margem*100:.1f}%")
    """)
    
    print("\n" + "=" * 70)
    print("Para executar com dados reais:")
    print("1. Obtenha o Shop ID via autorização")
    print("2. Substitua as credenciais no código")
    print("3. Execute o exemplo")
    print("=" * 70)


def exemplo_callback_handler():
    """Exemplo de handler para callback de autorização"""
    print("\n" + "=" * 70)
    print("HANDLER DE CALLBACK (Servidor Web)")
    print("=" * 70)
    
    print("""
    # Exemplo usando Flask ou FastAPI
    
    from flask import Flask, request
    
    app = Flask(__name__)
    
    @app.route('/callback')
    def shopee_callback():
        # Recebe parâmetros do callback
        params = request.args.to_dict()
        
        # Valida parâmetros
        auth = ShopeeAuth(PARTNER_ID, PARTNER_KEY, REDIRECT_URL, BASE_URL)
        success, shop_id, code = auth.validate_callback(params)
        
        if success:
            # Troca code por access_token
            access_token, refresh_token, expires_in = auth.get_access_token(shop_id, code)
            
            # Salve esses tokens de forma segura!
            print(f"Shop ID: {shop_id}")
            print(f"Access Token: {access_token[:20]}...")
            
            return "Autorização concluída com sucesso!"
        else:
            return "Erro na autorização", 400
    
    if __name__ == '__main__':
        app.run(port=8000)
    """)


def exemplo_renovacao_token():
    """Exemplo de renovação automática de token"""
    print("\n" + "=" * 70)
    print("RENOVAÇÃO AUTOMÁTICA DE TOKEN")
    print("=" * 70)
    
    print("""
    # O TokenManager já gerencia renovação automaticamente!
    
    token_manager = TokenManager(auth, shop_id=SHOP_ID)
    token_manager.set_tokens(access_token, refresh_token, expires_in)
    
    # Cria cliente
    client = ShopeeAPIClient(..., token_manager=token_manager, ...)
    
    # Quando fizer uma chamada:
    # - Se token válido: usa token atual
    # - Se token expirado: renova automaticamente usando refresh_token
    
    produtos = client.get_all_products()  # Renovação automática se necessário
    
    # Você também pode verificar manualmente:
    if not token_manager.is_token_valid():
        novo_token = token_manager.get_valid_token()
        print(f"Token renovado: {novo_token[:20]}...")
    """)


if __name__ == "__main__":
    exemplo_fluxo_completo()
    exemplo_callback_handler()
    exemplo_renovacao_token()
