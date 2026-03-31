"""
Script de teste do Banco de Dados SQLite
"""
import sys
from pathlib import Path

# Adiciona path do projeto
ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.adapters.database import DatabaseManager


def testar_conexao():
    """Testa conexão e inicialização do banco"""
    print("\n" + "="*60)
    print("TESTE 1: Conexão e Inicialização")
    print("="*60)
    
    try:
        db = DatabaseManager()
        print(f"✅ Banco de dados inicializado com sucesso")
        print(f"   Localização: {db.db_path}")
        return True
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def testar_produtos_fornecedor():
    """Testa operações com produtos do fornecedor"""
    print("\n" + "="*60)
    print("TESTE 2: Produtos do Fornecedor")
    print("="*60)
    
    try:
        db = DatabaseManager()
        
        # Produto de teste
        produto = {
            'codigo': 'TESTE001',
            'fornecedor': 'Clink',
            'titulo': 'Produto de Teste',
            'preco_custo': 15.90,
            'ean': '7891234567890',
            'mpn': 'TESTE001',
            'marca': 'Marca Teste',
            'categoria': 'Teste'
        }
        
        # Salvar
        sucesso = db.salvar_produto_fornecedor(produto)
        print(f"✅ Produto salvo: {sucesso}")
        
        # Buscar
        encontrado = db.buscar_produto_fornecedor('TESTE001', 'Clink')
        if encontrado:
            print(f"✅ Produto encontrado: {encontrado['titulo']} - R$ {encontrado['preco_custo']}")
        else:
            print("❌ Produto não encontrado")
        
        # Listar
        lista = db.listar_produtos_fornecedor(fornecedor='Clink', limit=10)
        print(f"✅ Total de produtos listados: {len(lista)}")
        
        return True
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def testar_oportunidades():
    """Testa operações com oportunidades"""
    print("\n" + "="*60)
    print("TESTE 3: Oportunidades de Arbitragem")
    print("="*60)
    
    try:
        db = DatabaseManager()
        
        # Oportunidade de teste
        oportunidade = {
            'codigo_fornecedor': 'TESTE001',
            'fornecedor': 'Clink',
            'item_id_marketplace': 'SHOP123',
            'marketplace': 'shopee',
            'margem_bruta': 0.45,
            'margem_liquida': 0.25,
            'score_confianca': 85.0,
            'classificacao': 'Oportunidade',
            'indice_tracao': 2.5,
            'preco_sugerido': 45.90,
            'roi_estimado': 150.0,
            'observacoes': ['Teste de observação', 'Margem boa']
        }
        
        # Salvar
        sucesso = db.salvar_oportunidade(oportunidade)
        print(f"✅ Oportunidade salva: {sucesso}")
        
        # Buscar
        oportunidades = db.buscar_oportunidades(
            fornecedor='Clink',
            margem_minima=0.20,
            limit=10
        )
        print(f"✅ Oportunidades encontradas: {len(oportunidades)}")
        
        for op in oportunidades[:3]:
            print(f"   - {op['codigo_fornecedor']}: Margem {op['margem_liquida']*100:.1f}%")
        
        # Estatísticas
        stats = db.estatisticas_oportunidades(dias=30)
        print(f"✅ Estatísticas: {stats}")
        
        return True
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def testar_historico_precos():
    """Testa histórico de preços"""
    print("\n" + "="*60)
    print("TESTE 4: Histórico de Preços")
    print("="*60)
    
    try:
        db = DatabaseManager()
        
        # Registrar alguns preços
        db.registrar_preco('PROD001', 10.00, 'custo', 'Clink', None)
        db.registrar_preco('PROD001', 12.50, 'custo', 'Clink', None)
        db.registrar_preco('PROD001', 15.00, 'custo', 'Clink', None)
        
        print("✅ 3 preços registrados")
        
        # Obter histórico
        historico = db.obter_variacao_preco('PROD001', 'Clink', dias=30)
        print(f"✅ Histórico obtido: {len(historico)} registros")
        
        for h in historico:
            print(f"   {h['data_registro']}: R$ {h['preco']}")
        
        # Analisar tendência
        tendencia = db.analisar_tendencia_preco('PROD001', 'Clink', dias=30)
        print(f"✅ Tendência: {tendencia['tendencia']}")
        print(f"   Variação: {tendencia['variacao_percentual']}%")
        print(f"   Preço inicial: R$ {tendencia['preco_inicial']}")
        print(f"   Preço atual: R$ {tendencia['preco_atual']}")
        
        return True
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def testar_estatisticas():
    """Testa estatísticas gerais"""
    print("\n" + "="*60)
    print("TESTE 5: Estatísticas Gerais")
    print("="*60)
    
    try:
        db = DatabaseManager()
        
        stats = db.obter_estatisticas_gerais()
        print(f"✅ Estatísticas obtidas:")
        print(f"   Produtos por fornecedor: {stats.get('produtos_por_fornecedor', {})}")
        print(f"   Total oportunidades: {stats.get('total_oportunidades', 0)}")
        print(f"   Total registros preço: {stats.get('total_registros_preco', 0)}")
        print(f"   Oportunidades por classificação: {stats.get('oportunidades_por_classificacao', {})}")
        
        return True
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def main():
    """Executa todos os testes"""
    print("\n" + "🚀"*30)
    print("TESTE DO SISTEMA DE CACHE/BANCO DE DADOS")
    print("🚀"*30)
    
    resultados = {
        'Conexão': testar_conexao(),
        'Produtos Fornecedor': testar_produtos_fornecedor(),
        'Oportunidades': testar_oportunidades(),
        'Histórico Preços': testar_historico_precos(),
        'Estatísticas': testar_estatisticas(),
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
        print("\n🎉 Todos os testes passaram! Sistema de cache pronto!")
    else:
        print("\n⚠️ Alguns testes falharam. Verifique os erros acima.")


if __name__ == "__main__":
    main()
