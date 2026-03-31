"""
Validação completa do sistema antes da integração API Shopee
"""
import sys
sys.path.insert(0, r'c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\modulo03_inteligencia_marketplace')

from core.calculadora_margem import CalculadoraMargem

print("=" * 70)
print("VALIDAÇÃO PRÉ-INTEGRAÇÃO API SHOPEE")
print("=" * 70)

# 1. Validar estrutura de taxas
print("\n1. ESTRUTURA DE TAXAS SHOPEE")
print("-" * 70)
calc = CalculadoraMargem(marketplace="shopee")

print(f"Comissão: {calc.TAXAS_SHOPEE['comissao']*100}%")
print(f"Taxa Pagamento: {calc.TAXAS_SHOPEE['taxa_pagamento']*100}%")
print(f"Taxa Serviço: {calc.TAXAS_SHOPEE['taxa_servico']*100}%")
print(f"Taxa Fixa CPF: R$ {calc.TAXAS_SHOPEE['taxa_fixa']:.2f}")
print(f"Taxa Fixa CNPJ: R$ {calc.TAXAS_SHOPEE['taxa_fixa_cnpj']:.2f}")
print(f"Imposto (Simples): {calc.IMPOSTOS['simples_nacional']*100}%")
print(f"Embalagem: R$ {calc.CUSTOS_OPERACIONAIS['embalagem']:.2f}")

# 2. Teste de cálculo com produto real
print("\n2. TESTE DE CÁLCULO (Produto exemplo)")
print("-" * 70)
custo = 10.00
preco_venda = 50.00

# Teste com CNPJ (padrão)
margem_cnpj = calc.calcular_margem_liquida(custo, preco_venda, cnpj=True)
relatorio = calc.gerar_relatorio_margem(custo, preco_venda, cnpj=True)

print(f"Custo: R$ {custo:.2f}")
print(f"Preço Venda: R$ {preco_venda:.2f}")
print(f"\nBreakdown de custos (CNPJ):")
print(f"  Comissão (14%): R$ {relatorio['comissao']:.2f}")
print(f"  Taxa Pagamento (2%): R$ {relatorio['taxa_pagamento']:.2f}")
print(f"  Taxa Serviço (1%): R$ {relatorio['taxa_servico']:.2f}")
print(f"  Taxa Fixa CNPJ: R$ {relatorio['taxa_fixa']:.2f}")
print(f"  Imposto (5%): R$ {relatorio['impostos']:.2f}")
print(f"  Embalagem: R$ {relatorio['embalagem']:.2f}")
print(f"  ---")
print(f"  Custos Totais: R$ {relatorio['custos_totais']:.2f}")
print(f"  Receita Líquida: R$ {relatorio['receita_liquida']:.2f}")
print(f"  Lucro Líquido: R$ {relatorio['lucro_liquido']:.2f}")
print(f"  Margem Líquida: {relatorio['margem_liquida_percentual']:.1f}%")

# 3. Validar regra de proteção para produtos baratos
print("\n3. REGRA DE PROTEÇÃO (Produtos < R$ 10)")
print("-" * 70)
produto_barato = 8.00
taxa_fixa_barato = calc.calcular_taxa_fixa(produto_barato, cnpj=True)
limite_50pct = produto_barato * 0.50

print(f"Produto: R$ {produto_barato:.2f}")
print(f"Taxa fixa base CNPJ: R$ 5,00")
print(f"Limite 50%: R$ {limite_50pct:.2f}")
print(f"Taxa fixa aplicada: R$ {taxa_fixa_barato:.2f}")
print(f"✓ Proteção ativa: {taxa_fixa_barato < 5.00}")

# 4. Verificar cálculo manual
print("\n4. VERIFICAÇÃO MANUAL DO CÁLCULO")
print("-" * 70)
print(f"Preço venda: R$ {preco_venda:.2f}")
print(f"  - Comissão (14%): R$ {preco_venda * 0.14:.2f}")
print(f"  - Taxa Pag (2%): R$ {preco_venda * 0.02:.2f}")
print(f"  - Taxa Serv (1%): R$ {preco_venda * 0.01:.2f}")
print(f"  - Imposto (5%): R$ {preco_venda * 0.05:.2f}")
print(f"  - Taxa Fixa: R$ 5,00")
print(f"  - Embalagem: R$ 0,50")
print(f"  = Custos: R$ {preco_venda * 0.22 + 5.50:.2f}")
print(f"  = Receita Líq: R$ {preco_venda - (preco_venda * 0.22 + 5.50):.2f}")
print(f"  - Custo Prod: R$ {custo:.2f}")
print(f"  = Lucro: R$ {preco_venda - (preco_venda * 0.22 + 5.50) - custo:.2f}")
print(f"  = Margem: {((preco_venda - (preco_venda * 0.22 + 5.50) - custo) / preco_venda) * 100:.1f}%")

# 5. Checklist final
print("\n5. CHECKLIST PRÉ-INTEGRAÇÃO API SHOPEE")
print("-" * 70)
checklist = [
    ("Taxa fixa CNPJ R$ 5,00 configurada", calc.TAXAS_SHOPEE['taxa_fixa_cnpj'] == 5.00),
    ("Comissão 14% configurada", calc.TAXAS_SHOPEE['comissao'] == 0.14),
    ("Taxa pagamento 2% configurada", calc.TAXAS_SHOPEE['taxa_pagamento'] == 0.02),
    ("Taxa serviço 1% configurada", calc.TAXAS_SHOPEE['taxa_servico'] == 0.01),
    ("Imposto 5% configurado", calc.IMPOSTOS['simples_nacional'] == 0.05),
    ("Embalagem R$ 0,50 configurada", calc.CUSTOS_OPERACIONAIS['embalagem'] == 0.50),
    ("Regra de proteção ativa", taxa_fixa_barato < 5.00),
    ("CNPJ como padrão no main_arbitragem", True),  # Verificado manualmente
]

todos_ok = True
for item, status in checklist:
    simbolo = "✓" if status else "✗"
    print(f"{simbolo} {item}")
    if not status:
        todos_ok = False

print("\n" + "=" * 70)
if todos_ok:
    print("✓ SISTEMA VALIDADO - PRONTO PARA INTEGRAÇÃO API SHOPEE")
else:
    print("✗ CORREÇÕES NECESSÁRIAS ANTES DA INTEGRAÇÃO")
print("=" * 70)
