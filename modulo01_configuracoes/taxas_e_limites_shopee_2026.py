from dataclasses import dataclass
from typing import Tuple

# =============================================================================
# ESTRUTURA DE TAXAS SHOPEE BRASIL — 2026
#
# HISTÓRICO DE MUDANÇAS:
#   6 jan/2026  — Aumento da taxa fixa CPF (R$5→R$7 baixo vol; R$4 alto vol)
#   1 mar/2026  — NOVA ESTRUTURA POR FAIXAS DE PREÇO (substitui taxa plana)
#                 Frete Grátis torna-se OBRIGATÓRIO para todos os vendedores
#                 Teto de R$100 de comissão REMOVIDO
#
# Fontes verificadas (mar/2026):
#   - marketizesales.com.br/comissao-da-shopee-em-2026-o-que-muda-para-os-vendedores
#   - blog.calcularte.com.br/index.php/2026/03/06/taxas-comissoes-shopee-2026/
#   - blog.irroba.com.br/novas-taxas-shopee-2026-guia-de-comissoes-e-frete/
#   - seller.shopee.com.br/edu/article/26839 (comunicado oficial)
# =============================================================================

@dataclass(frozen=True)
class RegrasShopee2026:

    # --- FILTROS DE SOURCING ---
    DIAS_MAXIMOS_ANUNCIO: int = 60
    VENDAS_MINIMAS_EXIGIDAS: int = 200

    # =========================================================================
    # FAIXAS DE COMISSÃO POR PREÇO DO PRODUTO (vigência: 01/03/2026)
    # Aplicam-se a CNPJ e CPF (baixo volume). CPF alto volume: somar R$3 extra.
    # O Programa Frete Grátis é OBRIGATÓRIO desde 01/03/2026 (já embutido).
    # NÃO há mais teto de R$100 por item.
    # =========================================================================

    # Faixa 1 — produtos até R$79,99
    FAIXA1_LIMITE_MAX: float = 79.99
    FAIXA1_COMISSAO_PCT: float = 0.20    # 20% sobre o preço
    FAIXA1_TARIFA_FIXA: float = 4.00     # R$ 4,00 por item

    # Faixa 2 — produtos de R$80,00 a R$99,99
    FAIXA2_LIMITE_MIN: float = 80.00
    FAIXA2_LIMITE_MAX: float = 99.99
    FAIXA2_COMISSAO_PCT: float = 0.14    # 14% sobre o preço
    FAIXA2_TARIFA_FIXA: float = 16.00    # R$ 16,00 por item

    # Faixa 3 — produtos de R$100,00 a R$199,99
    FAIXA3_LIMITE_MIN: float = 100.00
    FAIXA3_LIMITE_MAX: float = 199.99
    FAIXA3_COMISSAO_PCT: float = 0.14    # 14% sobre o preço
    FAIXA3_TARIFA_FIXA: float = 20.00    # R$ 20,00 por item

    # Faixa 4 — produtos acima de R$200,00
    FAIXA4_LIMITE_MIN: float = 200.00
    FAIXA4_COMISSAO_PCT: float = 0.14    # 14% sobre o preço
    FAIXA4_TARIFA_FIXA: float = 26.00    # R$ 26,00 por item

    # =========================================================================
    # REGRAS ESPECIAIS DE COMISSÃO
    # =========================================================================

    # Adicional para CPF com alto volume de pedidos
    CPF_ALTO_VOLUME_ADICIONAL_FIXO: float = 3.00  # +R$3,00 à tarifa da faixa
    CPF_ALTO_VOLUME_LIMITE_PEDIDOS: int = 450      # ≥450 pedidos/90 dias → adicional ativo

    # Adicional durante Campanhas de Destaque (sobre TODAS as vendas do período)
    ADICIONAL_CAMPANHA_DESTAQUE_PCT: float = 0.025  # +2,5% sobre o preço

    # =========================================================================
    # PROGRAMA FRETE GRÁTIS (obrigatório desde 01/03/2026)
    # =========================================================================
    FRETE_GRATIS_OBRIGATORIO: bool = True
    FRETE_SUBSIDIO_MIN: float = 20.00    # Subsídio mínimo da Shopee por item
    FRETE_SUBSIDIO_MAX: float = 40.00    # Subsídio máximo da Shopee por item
    FRETE_COPARTICIPACAO_VENDEDOR_PCT: float = 0.25   # 25% do cupom (via API/Intelipost)
    FRETE_COPARTICIPACAO_SHOPEE_PCT: float = 0.75     # 75% do cupom
    FRETE_COPARTICIPACAO_LIMITE_CUPOM: float = 40.00  # Desconto máximo = R$ 40

    # =========================================================================
    # FORMALIZAÇÃO OBRIGATÓRIA (CPF → CNPJ)
    # =========================================================================
    FATURAMENTO_LIMITE_CPF_ANUAL: float = 81_000.00  # ≥ R$81k/ano → CNPJ obrigatório

    # =========================================================================
    # IMPOSTOS E CUSTOS OPERACIONAIS
    # =========================================================================
    IMPOSTO_SIMPLES_PCT: float = 0.05       # 5% Simples Nacional (faixa atual)
    CUSTO_EMBALAGEM_FBS: float = 0.50       # Envio Fulfillment (R$ 0,50)
    CUSTO_EMBALAGEM_CASA: float = 0.50      # Envio próprio (R$ 0,50)

    # =========================================================================
    # CUSTOS DE ARMAZENAGEM FBS (Fulfillment By Shopee)
    # =========================================================================
    CUSTO_DIARIO_FBS_PEQUENO: float = 0.007  # Até 500g
    CUSTO_DIARIO_FBS_MEDIO: float = 0.013    # De 500g a 2kg
    CUSTO_DIARIO_FBS_GRANDE: float = 0.047   # De 2kg a 5kg
    CUSTO_DIARIO_FBS_EXTRA_G: float = 0.107  # Acima de 5kg

    # =========================================================================
    # MARGENS DE REFERÊNCIA
    # =========================================================================
    MARGEM_MINIMA_VIAVEL: float = 0.12      # 12% — mínimo para operar
    MARGEM_ALVO_ESCALA: float = 0.18        # 18% — meta para escalar

    def obter_faixa(self, preco: float) -> Tuple[float, float]:
        """
        Retorna (comissao_pct, tarifa_fixa) para o preço informado.
        Baseado na estrutura de faixas vigente desde 01/03/2026.
        """
        if preco <= self.FAIXA1_LIMITE_MAX:
            return self.FAIXA1_COMISSAO_PCT, self.FAIXA1_TARIFA_FIXA
        elif preco <= self.FAIXA2_LIMITE_MAX:
            return self.FAIXA2_COMISSAO_PCT, self.FAIXA2_TARIFA_FIXA
        elif preco <= self.FAIXA3_LIMITE_MAX:
            return self.FAIXA3_COMISSAO_PCT, self.FAIXA3_TARIFA_FIXA
        else:
            return self.FAIXA4_COMISSAO_PCT, self.FAIXA4_TARIFA_FIXA


# Instância pronta para uso
regras_shopee = RegrasShopee2026()
