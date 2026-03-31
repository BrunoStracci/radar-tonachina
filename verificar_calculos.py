"""
Verificar cálculos do relatório
"""
import sys
sys.path.insert(0, r'c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\modulo03_inteligencia_marketplace')

from core.entidades import Oportunidade, ProdutoFornecedor, ProdutoMarketplace

# Criar oportunidade de teste
prod_forn = ProdutoFornecedor(
    codigo="TEST001",
    titulo="Produto Teste",
    preco_custo=100.0,
    quantidade_minima=10  # Qtd mínima alta
)

prod_mp = ProdutoMarketplace(
    item_id="SIM_TEST001",
    titulo="Produto Teste",
    preco_venda=200.0,
    vendas_totais=0,
    estoque_disponivel=100
)

op = Oportunidade(
    produto_fornecedor=prod_forn,
    produto_marketplace=prod_mp,
    margem_bruta=0.50,
    margem_liquida=0.454,  # 45.4%
    score_confianca=100.0,
    classificacao="Teste",
    indice_tracao=1.0,
    preco_sugerido=200.0,
    roi_estimado=45.4
)

print("Teste de cálculo:")
print(f"  Preço custo: R$ {prod_forn.preco_custo:.2f}")
print(f"  Preço venda: R$ {op.preco_sugerido:.2f}")
print(f"  Margem líquida: {op.margem_liquida*100:.1f}%")
print(f"  Quantidade mínima: {prod_forn.quantidade_minima}")
print()
print(f"  Investimento calculado: R$ {op.calcular_investimento_necessario():.2f}")
print(f"  (Esperado: R$ {prod_forn.preco_custo * prod_forn.quantidade_minima:.2f})")
print()
print(f"  Lucro unitário: R$ {op.calcular_lucro_unitario():.2f}")
print(f"  (Esperado: R$ {op.preco_sugerido * op.margem_liquida:.2f})")
print()

# Simular relatório
from core.entidades import RelatorioArbitragem

relatorio = RelatorioArbitragem(oportunidades=[op])
relatorio.calcular_estatisticas()

print("Relatório:")
print(f"  Investimento total: R$ {relatorio.investimento_total_necessario:.2f}")
print(f"  Lucro potencial: R$ {relatorio.lucro_potencial_total:.2f}")
print(f"  Margem média: {relatorio.margem_media*100:.1f}%")

# Cálculo correto
lucro_esperado = relatorio.investimento_total_necessario * relatorio.margem_media
print(f"\n  Lucro ESPERADO (investimento × margem): R$ {lucro_esperado:.2f}")
print(f"  Diferença: R$ {relatorio.lucro_potencial_total - lucro_esperado:.2f}")
