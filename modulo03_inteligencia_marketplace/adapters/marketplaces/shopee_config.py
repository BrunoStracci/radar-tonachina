"""
Configurações da API Shopee
Gerencia credenciais e configurações de conexão com a Shopee Open Platform
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Carrega variáveis de ambiente
load_dotenv()


class ShopeeConfig:
    """Configurações centralizadas da API Shopee"""
    
    # Credenciais da API
    PARTNER_ID: Optional[str] = os.getenv("SHOPEE_PARTNER_ID")
    PARTNER_KEY: Optional[str] = os.getenv("SHOPEE_PARTNER_KEY")
    SHOP_ID: Optional[str] = os.getenv("SHOPEE_SHOP_ID")
    
    # URLs da API
    BASE_URL: str = os.getenv("SHOPEE_BASE_URL", "https://partner.shopeemobile.com")
    TEST_URL: str = "https://partner.test-stable.shopeemobile.com"
    REDIRECT_URL: str = os.getenv("SHOPEE_REDIRECT_URL", "https://localhost:8000/callback")
    
    # Endpoints principais
    ENDPOINTS = {
        "auth": "/api/v2/shop/auth_partner",
        "token": "/api/v2/auth/token/get",
        "refresh_token": "/api/v2/auth/access_token/get",
        "shop_info": "/api/v2/shop/get_shop_info",
        "product_list": "/api/v2/product/get_item_list",
        "product_detail": "/api/v2/product/get_item_base_info",
        "product_search": "/api/v2/product/search_item",
        "order_list": "/api/v2/order/get_order_list",
        "order_detail": "/api/v2/order/get_order_detail",
    }
    
    @classmethod
    def is_configured(cls) -> bool:
        """Verifica se todas as credenciais necessárias estão configuradas"""
        return all([
            cls.PARTNER_ID,
            cls.PARTNER_KEY,
            cls.SHOP_ID
        ])
    
    @classmethod
    def get_missing_credentials(cls) -> list:
        """Retorna lista de credenciais faltantes"""
        missing = []
        if not cls.PARTNER_ID:
            missing.append("SHOPEE_PARTNER_ID")
        if not cls.PARTNER_KEY:
            missing.append("SHOPEE_PARTNER_KEY")
        if not cls.SHOP_ID:
            missing.append("SHOPEE_SHOP_ID")
        return missing
    
    @classmethod
    def validate(cls) -> bool:
        """Valida configurações e imprime status"""
        print("=" * 60)
        print("CONFIGURAÇÃO API SHOPEE")
        print("=" * 60)
        
        if cls.is_configured():
            print(f"✓ Partner ID: {cls.PARTNER_ID[:10]}...")
            print(f"✓ Shop ID: {cls.SHOP_ID}")
            print(f"✓ Ambiente: {'Produção' if 'shopeemobile.com' in cls.BASE_URL else 'Teste'}")
            print(f"✓ Base URL: {cls.BASE_URL}")
            print("=" * 60)
            return True
        else:
            missing = cls.get_missing_credentials()
            print(f"✗ Credenciais faltantes: {', '.join(missing)}")
            print("=" * 60)
            return False
    
    @classmethod
    def use_test_environment(cls):
        """Muda para ambiente de testes (sandbox)"""
        cls.BASE_URL = cls.TEST_URL
        print(f"✓ Ambiente alterado para: {cls.BASE_URL}")
    
    @classmethod
    def get_api_url(cls, endpoint_key: str) -> str:
        """Retorna URL completa para um endpoint"""
        endpoint = cls.ENDPOINTS.get(endpoint_key, "")
        return f"{cls.BASE_URL}{endpoint}"


# Instância global para acesso fácil
shopee_config = ShopeeConfig()
