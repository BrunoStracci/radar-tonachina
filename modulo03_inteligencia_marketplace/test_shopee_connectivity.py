"""
Script para testar conectividade com endpoints da Shopee

Testa conexão com:
- Shopee Open Platform
- Partner API
- Sandbox/Test environment
"""

import requests
import sys


def test_shopee_connectivity():
    """Testa conectividade com endpoints da Shopee"""
    
    print("=" * 60)
    print("🔍 TESTE DE CONECTIVIDADE - SHOPEE API")
    print("=" * 60)
    print()
    
    endpoints = [
        ("Shopee Open Platform", "https://open.shopee.com"),
        ("Partner API", "https://partner.shopeemobile.com"),
        ("Sandbox Test", "https://account.sandbox.test-stable.shopee.com"),
        ("Shopee Brasil", "https://shopee.com.br"),
        ("API Partner (BR)", "https://partner.shopeemobile.com/api/v2/shop/get_shop_info")
    ]
    
    results = []
    
    for name, endpoint in endpoints:
        print(f"Testando: {name}")
        print(f"URL: {endpoint}")
        
        try:
            response = requests.get(
                endpoint, 
                timeout=10,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )
            
            status = response.status_code
            
            if status == 200:
                print(f"✅ Status: {status} - OK")
                results.append((name, "OK", status))
            elif status == 403:
                print(f"⚠️  Status: {status} - Forbidden (pode precisar autenticação)")
                results.append((name, "FORBIDDEN", status))
            elif status == 404:
                print(f"⚠️  Status: {status} - Not Found")
                results.append((name, "NOT_FOUND", status))
            else:
                print(f"⚠️  Status: {status}")
                results.append((name, "OTHER", status))
                
        except requests.exceptions.Timeout:
            print(f"❌ ERRO: Timeout (> 10s)")
            results.append((name, "TIMEOUT", None))
            
        except requests.exceptions.ConnectionError as e:
            print(f"❌ ERRO: Falha de conexão - {str(e)[:100]}")
            results.append((name, "CONNECTION_ERROR", None))
            
        except Exception as e:
            print(f"❌ ERRO: {type(e).__name__} - {str(e)[:100]}")
            results.append((name, "ERROR", None))
        
        print("-" * 60)
        print()
    
    # Resumo
    print("=" * 60)
    print("📊 RESUMO DOS TESTES")
    print("=" * 60)
    print()
    
    success_count = sum(1 for _, status, _ in results if status == "OK")
    total_count = len(results)
    
    for name, status, code in results:
        emoji = "✅" if status == "OK" else "⚠️" if status in ["FORBIDDEN", "NOT_FOUND"] else "❌"
        code_str = f"({code})" if code else ""
        print(f"{emoji} {name}: {status} {code_str}")
    
    print()
    print(f"Total: {success_count}/{total_count} endpoints acessíveis")
    print()
    
    # Diagnóstico
    print("=" * 60)
    print("🔧 DIAGNÓSTICO")
    print("=" * 60)
    print()
    
    if success_count == 0:
        print("❌ PROBLEMA CRÍTICO: Nenhum endpoint acessível")
        print()
        print("Possíveis causas:")
        print("  1. Firewall bloqueando conexões")
        print("  2. Proxy corporativo")
        print("  3. Problema de DNS")
        print("  4. Sem conexão com internet")
        print()
        print("Soluções:")
        print("  - Verificar firewall/antivírus")
        print("  - Testar em outra rede (4G)")
        print("  - Verificar configurações de proxy")
        
    elif success_count < total_count:
        print("⚠️  PARCIALMENTE ACESSÍVEL")
        print()
        print("Alguns endpoints não estão acessíveis.")
        print("Isso pode ser normal (alguns endpoints requerem autenticação).")
        
    else:
        print("✅ CONECTIVIDADE OK")
        print()
        print("Todos os endpoints estão acessíveis.")
        print("O problema do captcha pode ser:")
        print("  - Proteção anti-bot da Shopee")
        print("  - Problema específico do navegador")
        print("  - Cache/cookies corrompidos")
        print()
        print("Tente:")
        print("  1. Limpar cache e cookies")
        print("  2. Usar modo anônimo")
        print("  3. Testar em outro navegador")
    
    print()
    print("=" * 60)
    
    return results


if __name__ == "__main__":
    try:
        test_shopee_connectivity()
    except KeyboardInterrupt:
        print("\n\n⚠️  Teste interrompido pelo usuário")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ ERRO FATAL: {e}")
        sys.exit(1)
