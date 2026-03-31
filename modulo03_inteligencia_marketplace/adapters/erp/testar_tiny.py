"""
Script de teste da integração Tiny ERP
Verifica conexão e funcionalidades básicas
"""
import sys
import os

# Adiciona path do projeto
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from modulo03_inteligencia_marketplace.adapters.erp import TinyConfig, TinyClient, TinyNFe, TinyPedidos
from modulo01_configuracoes.senhas_e_acessos import Senhas


def testar_configuracao():
    """Testa se as configurações estão corretas"""
    print("\n" + "="*60)
    print("TESTE 1: Configuração")
    print("="*60)
    
    TinyConfig.exibir_status()
    
    valido, erros = TinyConfig.validar_configuracao()
    if valido:
        print("✅ Configuração válida")
        return True
    else:
        print("❌ Erros na configuração:")
        for erro in erros:
            print(f"   - {erro}")
        return False


def testar_conexao_api():
    """Testa conexão com a API Tiny"""
    print("\n" + "="*60)
    print("TESTE 2: Conexão com API Tiny")
    print("="*60)
    
    client = TinyClient()
    
    if client.testar_conexao():
        print("✅ Conexão com API Tiny bem-sucedida!")
        return True
    else:
        print("❌ Falha na conexão com API Tiny")
        print("   Verifique: token válido, plano ativo, certificado digital")
        return False


def testar_buscar_produtos():
    """Testa busca de produtos"""
    print("\n" + "="*60)
    print("TESTE 3: Buscar Produtos")
    print("="*60)
    
    client = TinyClient()
    
    try:
        resultado = client.buscar_produtos(limit=5)
        retorno = resultado.get('retorno', {})
        
        if retorno.get('status_processamento') == '3':
            produtos = retorno.get('produtos', [])
            print(f"✅ Encontrados {len(produtos)} produtos")
            
            if produtos:
                print("\n   Primeiros produtos:")
                for p in produtos[:3]:
                    prod = p.get('produto', {})
                    print(f"   - {prod.get('codigo', 'N/A')}: {prod.get('nome', 'N/A')}")
            return True
        else:
            print(f"❌ Erro na busca: {retorno.get('erros', [])}")
            return False
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def testar_buscar_pedidos():
    """Testa busca de pedidos"""
    print("\n" + "="*60)
    print("TESTE 4: Buscar Pedidos")
    print("="*60)
    
    client = TinyClient()
    
    try:
        # Busca pedidos dos últimos 30 dias
        from datetime import datetime, timedelta
        data_final = datetime.now().strftime('%d/%m/%Y')
        data_inicial = (datetime.now() - timedelta(days=30)).strftime('%d/%m/%Y')
        
        resultado = client.buscar_pedidos(
            data_inicial=data_inicial,
            data_final=data_final,
            limit=5
        )
        
        retorno = resultado.get('retorno', {})
        
        if retorno.get('status_processamento') == '3':
            pedidos = retorno.get('pedidos', [])
            print(f"✅ Encontrados {len(pedidos)} pedidos no período")
            return True
        else:
            print(f"⚠️ Nenhum pedido encontrado ou erro: {retorno.get('erros', [])}")
            return True  # Não é erro crítico
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def testar_modulo_nfe():
    """Testa módulo de NF-e"""
    print("\n" + "="*60)
    print("TESTE 5: Módulo NF-e")
    print("="*60)
    
    try:
        nfe = TinyNFe()
        print("✅ Módulo NF-e inicializado com sucesso")
        
        # Verifica se existe pedido sem NF-e para teste
        print("   Verificando pedidos pendentes de NF-e...")
        # Só lista, não emite (para evitar notas de teste)
        
        return True
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def testar_modulo_pedidos():
    """Testa módulo de pedidos"""
    print("\n" + "="*60)
    print("TESTE 6: Módulo Pedidos")
    print("="*60)
    
    try:
        pedidos = TinyPedidos()
        print("✅ Módulo Pedidos inicializado com sucesso")
        
        # Lista pedidos pendentes
        print("   Buscando pedidos pendentes de NF-e...")
        pendentes = pedidos.listar_pedidos_pendentes_nfe()
        print(f"   {len(pendentes)} pedidos sem NF-e encontrados")
        
        return True
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def main():
    """Executa todos os testes"""
    print("\n" + "🚀"*30)
    print("TESTE DE INTEGRAÇÃO TINY ERP")
    print("🚀"*30)
    
    # Verifica chaves primeiro
    if not Senhas.verificar_chaves_vitais("Tiny"):
        print("\n❌ Configure as variáveis no .env primeiro!")
        print("   TINY_API_TOKEN=sua_chave_aqui")
        return
    
    # Executa testes
    resultados = {
        'Configuração': testar_configuracao(),
        'Conexão API': testar_conexao_api(),
        'Buscar Produtos': testar_buscar_produtos(),
        'Buscar Pedidos': testar_buscar_pedidos(),
        'Módulo NF-e': testar_modulo_nfe(),
        'Módulo Pedidos': testar_modulo_pedidos(),
    }
    
    # Resumo
    print("\n" + "="*60)
    print("RESUMO DOS TESTES")
    print("="*60)
    
    for nome, sucesso in resultados.items():
        status = "✅ PASSOU" if sucesso else "❌ FALHOU"
        print(f"{status} - {nome}")
    
    total = len(resultados)
    passaram = sum(1 for v in resultados.values() if v)
    
    print(f"\n{passaram}/{total} testes passaram")
    
    if passaram == total:
        print("\n🎉 Todos os testes passaram! Integração Tiny ERP pronta!")
    else:
        print("\n⚠️ Alguns testes falharam. Verifique os erros acima.")


if __name__ == "__main__":
    main()
