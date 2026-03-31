"""
Teste rápido para validar as taxas Shopee atualizadas
"""
import sys
sys.path.insert(0, r'c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\modulo03_inteligencia_marketplace')

from core.calculadora_margem import CalculadoraMargem
from modulo01_configuracoes.taxas_e_limites_shopee_2026 import regras_shopee

print("=" * 60)
print("VALIDAÇÃO DAS TAXAS SHOPEE 2026")
print("=" * 60)

# Testar valores das constantes
print("\n📋 CONSTANTES (calculadora_margem.py):")
print(f"  Taxa fixa CPF: R$ {CalculadoraMargem.TAXAS_SHOPEE['taxa_fixa']:.2f}")
print(f"  Taxa fixa CNPJ: R$ {CalculadoraMargem.TAXAS_SHOPEE['taxa_fixa_cnpj']:.2f}")
print(f"  Regra proteção: {CalculadoraMargem.REGRA_PROTECAO_TAXA_FIXA*100:.0f}% do preço")

print("\n📋 CONSTANTES (taxas_e_limites_shopee_2026.py):")
print(f"  Taxa fixa CPF: R$ {regras_shopee.TAXA_FIXA_CPF:.2f}")
print(f"  Taxa fixa CNPJ: R$ {regras_shopee.TAXA_FIXA_CNPJ:.2f}")
print(f"  Limite proteção: R$ {regras_shopee.TAXA_FIXA_LIMITE_PROTECAO_VALOR:.2f}")
print(f"  % Proteção: {regras_shopee.TAXA_FIXA_LIMITE_PROTECAO_PCT*100:.0f}%")

# Testar cálculo
print("\n📊 TESTE DE CÁLCULO:")
calc = CalculadoraMargem(marketplace="shopee")

# Produto exemplo: custo R$ 20,00, venda R$ 60,00
custo = 20.0
preco_venda = 60.0

print(f"\n  Produto: Custo R$ {custo:.2f}, Preço venda R$ {preco_venda:.2f}")

# Teste CPF
taxa_fixa_cpf = calc.calcular_taxa_fixa(preco_venda, cnpj=False)
margem_cpf = calc.calcular_margem_liquida(custo, preco_venda, cnpj=False)
print(f"\n  [CPF] Taxa fixa: R$ {taxa_fixa_cpf:.2f} | Margem líquida: {margem_cpf*100:.1f}%")

# Teste CNPJ
taxa_fixa_cnpj = calc.calcular_taxa_fixa(preco_venda, cnpj=True)
margem_cnpj = calc.calcular_margem_liquida(custo, preco_venda, cnpj=True)
print(f"  [CNPJ] Taxa fixa: R$ {taxa_fixa_cnpj:.2f} | Margem líquida: {margem_cnpj*100:.1f}%")

# Teste regra de proteção (produto barato)
print("\n📊 TESTE REGRA DE PROTEÇÃO:")
preco_barato = 8.0  # Abaixo de R$ 10
taxa_cpf_barato = calc.calcular_taxa_fixa(preco_barato, cnpj=False)
taxa_cnpj_barato = calc.calcular_taxa_fixa(preco_barato, cnpj=True)
print(f"  Produto R$ {preco_barato:.2f}:")
print(f"    [CPF] Taxa fixa: R$ {taxa_cpf_barato:.2f} (seria R$ 7.00, mas limitada a 50%)")
print(f"    [CNPJ] Taxa fixa: R$ {taxa_cnpj_barato:.2f} (seria R$ 5.00, mas limitada a 50%)")

print("\n" + "=" * 60)
print("✅ TESTE CONCLUÍDO")
print("=" * 60)
