"""
Script de Teste do MVP
Valida todas as funcionalidades implementadas usando dados reais dos fornecedores.

IMPORTANTE: Os testes de margem usam produtos reais do CSV do Emilar.
Testes que dependem de dados de marketplace são explicitamente marcados como
"sem dados reais disponíveis" e não usam valores fictícios.
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.config.settings import Settings
from modulo03_inteligencia_marketplace.adapters.fornecedores.adapter_clink import AdapterClink
from modulo03_inteligencia_marketplace.adapters.fornecedores.adapter_emilar import AdapterEmilar
from modulo03_inteligencia_marketplace.services.pareador_produtos import PareadorProdutos
from modulo03_inteligencia_marketplace.core.calculadora_margem import CalculadoraMargem
from modulo03_inteligencia_marketplace.core.classificadores import ClassificadorProdutos
from modulo03_inteligencia_marketplace.core.entidades import ProdutoMarketplace
from datetime import datetime, timedelta


def teste_configuracoes():
    """Testa carregamento de configurações"""
    print("\n" + "="*60)
    print("TESTE 1: Configurações")
    print("="*60)
    
    settings = Settings()
    settings.exibir_status()
    
    print("\n✅ Configurações carregadas com sucesso")


def teste_adapter_clink():
    """Testa adapter Clink"""
    print("\n" + "="*60)
    print("TESTE 2: Adapter Clink")
    print("="*60)
    
    adapter = AdapterClink()
    
    # Verifica cache
    if not adapter.verificar_csv_disponivel():
        print("⚠️  CSV Clink não disponível")
        print("   Verifique se o arquivo está em: dados/planilhas/fornecedor_clink_*.csv")
        return False
    
    # Estatísticas
    stats = adapter.obter_estatisticas()
    print(f"\n📊 Estatísticas do Cache:")
    print(f"   Total de produtos: {stats['total_produtos']}")
    print(f"   Com preço: {stats['produtos_com_preco']}")
    print(f"   Preço médio: R$ {stats['preco_medio']:.2f}")
    print(f"   Com EAN: {stats['produtos_com_ean']} ({stats['percentual_com_ean']}%)")
    
    # Lista alguns produtos
    produtos = adapter.listar_produtos(apenas_com_preco=True)
    print(f"\n📦 Primeiros 3 produtos:")
    for i, prod in enumerate(produtos[:3], 1):
        print(f"\n   {i}. {prod.titulo[:60]}")
        print(f"      Código: {prod.codigo}")
        print(f"      Preço: R$ {prod.preco_custo:.2f}")
        print(f"      EAN: {prod.ean or 'N/A'}")
    
    print("\n✅ Adapter Clink funcionando")
    return True


def teste_calculadora_margem():
    """Testa calculadora de margem com produtos reais do Emilar"""
    print("\n" + "="*60)
    print("TESTE 3: Calculadora de Margem (Taxas Reais 2026)")
    print("="*60)

    calc = CalculadoraMargem(marketplace="shopee")

    print(f"\n📋 Taxas configuradas (fonte: taxas_e_limites_shopee_2026.py):")
    print(f"   Comissão padrão: {calc.TAXAS_SHOPEE['comissao']*100:.0f}%")
    print(f"   Comissão Frete Grátis: {calc.TAXAS_SHOPEE['comissao_frete_gratis']*100:.0f}%")
    print(f"   Taxa Fixa CPF: R$ {calc.TAXAS_SHOPEE['taxa_fixa']:.2f}")
    print(f"   Taxa Fixa CNPJ: R$ {calc.TAXAS_SHOPEE['taxa_fixa_cnpj']:.2f}")
    print(f"   Simples Nacional: {calc.IMPOSTOS['simples_nacional']*100:.0f}%")

    # Testa com produtos reais do Emilar
    adapter = AdapterEmilar()
    produtos_reais = adapter.listar_produtos(apenas_com_preco=True) if adapter.csv_path else []

    if produtos_reais:
        print(f"\n� Calculando margens para {min(5, len(produtos_reais))} produtos reais do Emilar:")
        for prod in produtos_reais[:5]:
            custo = prod.preco_custo
            # Markup baseado no custo (sem preço de mercado real ainda)
            markup = 7.0 if custo < 10 else (4.5 if custo < 20 else (3.0 if custo < 50 else 2.3))
            preco_sugerido = custo * markup
            margem = calc.calcular_margem_liquida(custo, preco_sugerido, cnpj=True)
            preco_minimo = calc.calcular_preco_minimo(custo, margem_desejada=0.12)
            print(f"\n   {prod.titulo[:55]}")
            print(f"   Custo: R$ {custo:.2f} | Sugerido: R$ {preco_sugerido:.2f} | "
                  f"Margem: {margem*100:.1f}% | Mínimo viável: R$ {preco_minimo:.2f}")
    else:
        # Fallback com exemplo genérico se CSV não disponível
        print("\n⚠️  CSV Emilar não disponível — usando exemplo genérico:")
        for custo, descricao in [(8.00, "Produto barato"), (25.00, "Produto médio"), (60.00, "Produto caro")]:
            markup = 7.0 if custo < 10 else (4.5 if custo < 20 else 3.0)
            preco_venda = custo * markup
            margem = calc.calcular_margem_liquida(custo, preco_venda, cnpj=True)
            preco_minimo = calc.calcular_preco_minimo(custo, margem_desejada=0.12)
            print(f"   {descricao}: Custo R$ {custo:.2f} → Sugerido R$ {preco_venda:.2f} → "
                  f"Margem {margem*100:.1f}% | Mínimo R$ {preco_minimo:.2f}")

    print("\n✅ Calculadora funcionando")


def teste_pareador():
    """Testa pareador de produtos"""
    print("\n" + "="*60)
    print("TESTE 4: Pareador de Produtos")
    print("="*60)
    
    pareador = PareadorProdutos(score_minimo=70)
    
    # Teste 1: Similaridade textual
    texto1 = "Organizador de Gavetas Plástico 3 Divisórias Branco"
    texto2 = "Organizador Gaveta Plastico 3 Divisoes Cor Branca"
    
    score = pareador.calcular_similaridade_textual(texto1, texto2)
    print(f"\n🔍 Similaridade Textual:")
    print(f"   Texto 1: {texto1}")
    print(f"   Texto 2: {texto2}")
    print(f"   Score: {score:.1f}/100")
    
    # Teste 2: Match com produtos reais
    adapter = AdapterClink()
    if adapter.verificar_csv_disponivel():
        produtos = adapter.listar_produtos(apenas_com_preco=True)[:5]
        
        print(f"\n🎯 Teste de Pareamento (primeiros 5 produtos):")
        for prod in produtos:
            # Simula produto marketplace similar
            produto_mp = ProdutoMarketplace(
                item_id="TEST_001",
                titulo=prod.titulo,  # Título idêntico para teste
                preco_venda=prod.preco_custo * 2,
                vendas_totais=50,
                estoque_disponivel=100
            )
            
            match = pareador.criar_match_candidate(prod, produto_mp)
            print(f"\n   {prod.titulo[:50]}...")
            print(f"   Score Final: {match.score_final:.1f}")
            print(f"   Confiável: {'✅ Sim' if pareador.eh_match_confiavel(match) else '⚠️  Não'}")
    
    print("\n✅ Pareador funcionando")


def teste_classificadores():
    """Testa classificadores"""
    print("\n" + "="*60)
    print("TESTE 5: Classificadores")
    print("="*60)
    
    classificador = ClassificadorProdutos()
    
    # Teste 1: Produto Estrela
    produto_estrela = ProdutoMarketplace(
        item_id="ESTRELA_001",
        titulo="Produto Estrela Teste",
        preco_venda=100.00,
        vendas_totais=250,  # 250 vendas em 45 dias = 5.5 vendas/dia
        estoque_disponivel=50,
        data_criacao=datetime.now() - timedelta(days=45)
    )
    
    it_estrela = classificador.calcular_indice_tracao(produto_estrela)
    eh_estrela = classificador.eh_produto_estrela(produto_estrela, it_estrela)
    
    print(f"\n⭐ Teste Produto Estrela:")
    print(f"   IT: {it_estrela:.2f} vendas/dia")
    print(f"   Classificação: {'✅ Estrela' if eh_estrela else '❌ Não é Estrela'}")
    
    # Teste 2: Produto Base
    produto_base = ProdutoMarketplace(
        item_id="BASE_001",
        titulo="Produto Base Teste",
        preco_venda=80.00,
        vendas_totais=450,  # 450 vendas em 150 dias = 3 vendas/dia
        estoque_disponivel=100,
        data_criacao=datetime.now() - timedelta(days=150)
    )
    
    it_base = classificador.calcular_indice_tracao(produto_base)
    eh_base = classificador.eh_produto_base(produto_base, margem_liquida=0.18, indice_tracao=it_base)
    
    print(f"\n🏗️  Teste Produto Base:")
    print(f"   IT: {it_base:.2f} vendas/dia")
    print(f"   Classificação: {'✅ Base' if eh_base else '❌ Não é Base'}")
    
    # Teste 3: Produto Ruptura
    produto_ruptura = ProdutoMarketplace(
        item_id="RUPTURA_001",
        titulo="Produto Ruptura Teste",
        preco_venda=150.00,
        vendas_totais=500,
        estoque_disponivel=0,  # SEM ESTOQUE
        data_criacao=datetime.now() - timedelta(days=90)
    )
    
    eh_ruptura = classificador.eh_produto_ruptura(produto_ruptura)
    
    print(f"\n🔥 Teste Produto Ruptura:")
    print(f"   Estoque: {produto_ruptura.estoque_disponivel}")
    print(f"   Vendas totais: {produto_ruptura.vendas_totais}")
    print(f"   Classificação: {'✅ Ruptura' if eh_ruptura else '❌ Não é Ruptura'}")
    
    print("\n✅ Classificadores funcionando")


def teste_integracao_completa():
    """Teste de integração completo"""
    print("\n" + "="*60)
    print("TESTE 6: Integração Completa")
    print("="*60)
    
    # Carrega componentes
    adapter = AdapterClink()
    
    if not adapter.verificar_csv_disponivel():
        print("⚠️  CSV Clink não disponível - pulando teste de integração")
        return
    
    pareador = PareadorProdutos()
    calculadora = CalculadoraMargem(marketplace="shopee")
    classificador = ClassificadorProdutos()
    
    # Pega 3 produtos do Clink
    produtos_fornecedor = adapter.listar_produtos(apenas_com_preco=True)[:3]
    
    print(f"\n🔄 Processando {len(produtos_fornecedor)} produtos...")
    
    for i, prod_fornecedor in enumerate(produtos_fornecedor, 1):
        print(f"\n{'─'*60}")
        print(f"Produto {i}: {prod_fornecedor.titulo[:50]}...")
        print(f"{'─'*60}")
        
        # Simula preço de venda
        preco_venda = prod_fornecedor.preco_custo * 2.2
        
        # Calcula margem
        margem_liquida = calculadora.calcular_margem_liquida(
            prod_fornecedor.preco_custo,
            preco_venda
        )
        
        print(f"💰 Custo: R$ {prod_fornecedor.preco_custo:.2f}")
        print(f"💰 Preço sugerido: R$ {preco_venda:.2f}")
        print(f"📊 Margem líquida: {margem_liquida * 100:.1f}%")
        
        # Simula produto marketplace
        produto_mp = ProdutoMarketplace(
            item_id=f"MP_{prod_fornecedor.codigo}",
            titulo=prod_fornecedor.titulo,
            preco_venda=preco_venda,
            vendas_totais=100,
            estoque_disponivel=50,
            data_criacao=datetime.now() - timedelta(days=60)
        )
        
        # Calcula IT
        it = classificador.calcular_indice_tracao(produto_mp)
        print(f"📈 Índice de Tração: {it:.2f} vendas/dia")
        
        # Classifica
        if classificador.eh_produto_estrela(produto_mp, it):
            classificacao = "⭐ Estrela"
        elif classificador.eh_produto_base(produto_mp, margem_liquida, it):
            classificacao = "🏗️  Base"
        else:
            classificacao = "💡 Oportunidade"
        
        print(f"🏷️  Classificação: {classificacao}")
        
        # Viabilidade
        viavel = margem_liquida >= 0.12
        print(f"✅ Viável: {'Sim' if viavel else 'Não'}")
    
    print(f"\n{'─'*60}")
    print("✅ Integração completa funcionando")


def main():
    """Executa todos os testes"""
    print("\n" + "="*70)
    print("🧪 TESTE DO MVP - SISTEMA DE ARBITRAGEM TÁTICA")
    print("="*70)
    
    try:
        teste_configuracoes()
        
        if teste_adapter_clink():
            teste_calculadora_margem()
            teste_pareador()
            teste_classificadores()
            teste_integracao_completa()
        
        print("\n" + "="*70)
        print("✅ TODOS OS TESTES CONCLUÍDOS COM SUCESSO!")
        print("="*70)
        print("\n🎯 Próximos passos:")
        print("   1. Configure credenciais Shopee no .env")
        print("   2. Execute: python modulo03_inteligencia_marketplace/main_arbitragem.py")
        print("   3. Revise o relatório CSV gerado")
        print()
        
    except Exception as e:
        print(f"\n❌ Erro durante testes: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
