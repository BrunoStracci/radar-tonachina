"""
Validador de Credenciais API Shopee
Verifica se as credenciais estão configuradas e são válidas
"""

import sys
sys.path.insert(0, r'c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\modulo03_inteligencia_marketplace')

from adapters.marketplaces.shopee_config import ShopeeConfig


def validar_credenciais():
    """Valida configuração das credenciais Shopee"""
    print("=" * 70)
    print("VALIDADOR DE CREDENCIAIS API SHOPEE")
    print("=" * 70)
    
    # Verifica se há credenciais configuradas
    missing = ShopeeConfig.get_missing_credentials()
    
    if missing:
        print("\n❌ CREDENCIAIS NÃO CONFIGURADAS")
        print("-" * 70)
        print("Faltam as seguintes variáveis no arquivo .env:\n")
        for cred in missing:
            print(f"  • {cred}")
        
        print("\n" + "-" * 70)
        print("PARA CONFIGURAR:")
        print("  1. Copie .env.example para .env")
        print("  2. Preencha as credenciais da Shopee")
        print("  3. Execute este validador novamente")
        print("=" * 70)
        return False
    
    # Credenciais configuradas - mostra resumo
    print("\n✅ CREDENCIAIS CONFIGURADAS")
    print("-" * 70)
    print(f"Partner ID: {ShopeeConfig.PARTNER_ID[:15]}...")
    print(f"Partner Key: {'*' * 20} (oculto)")
    print(f"Shop ID: {ShopeeConfig.SHOP_ID}")
    print(f"Base URL: {ShopeeConfig.BASE_URL}")
    print(f"Ambiente: {'Produção' if 'shopeemobile.com' in ShopeeConfig.BASE_URL else 'Teste'}")
    
    print("\n" + "-" * 70)
    print("PRÓXIMOS PASSOS:")
    print("  1. Implementar autenticação OAuth")
    print("  2. Obter access_token inicial")
    print("  3. Configurar renovação automática de token")
    print("  4. Testar chamadas à API")
    print("=" * 70)
    
    return True


if __name__ == "__main__":
    valido = validar_credenciais()
    sys.exit(0 if valido else 1)
