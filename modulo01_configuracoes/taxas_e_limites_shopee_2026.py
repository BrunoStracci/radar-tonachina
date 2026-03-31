from dataclasses import dataclass

# Fontes: Comunicado Oficial Shopee (jan/2026), seller.shopee.com.br/edu/article/26839,
#         mambadigital.com.br/blog/quais-sao-as-taxas-da-shopee/ (verificado mar/2026)

@dataclass(frozen=True)
class RegrasShopee2026:

    # --- FILTROS DE SOURCING ---
    DIAS_MAXIMOS_ANUNCIO: int = 60
    VENDAS_MINIMAS_EXIGIDAS: int = 200

    # -------------------------------------------------------------------------
    # COMISSÕES PERCENTUAIS (aplicadas sobre o valor do produto)
    # -------------------------------------------------------------------------
    COMISSAO_PADRAO_PCT: float = 0.14       # 14% — sem Programa de Frete Grátis
    ADICIONAL_FRETE_GRATIS_PCT: float = 0.06 # +6% ao aderir ao Programa de Frete Grátis
    COMISSAO_FRETE_GRATIS_PCT: float = 0.20  # 20% = 14% + 6% (Frete Grátis ativo)
    ADICIONAL_CAMPANHA_DESTAQUE_PCT: float = 0.025  # +2,5% durante Campanhas de Destaque

    # Teto máximo de comissão percentual por item (acima disso usa R$ 100 flat)
    COMISSAO_LIMITE_MAXIMO_VALOR: float = 100.00  # R$ 100,00 por item

    # -------------------------------------------------------------------------
    # TAXA FIXA POR ITEM (cobrada independente do valor do produto)
    # -------------------------------------------------------------------------
    # CNPJ
    TAXA_FIXA_CNPJ: float = 5.00            # R$ 5,00 — empresas (CNPJ)

    # CPF — diferencia por volume
    TAXA_FIXA_CPF: float = 7.00             # R$ 7,00 — CPF com < 450 pedidos/90 dias
    TAXA_FIXA_CPF_ALTO_VOLUME: float = 4.00 # R$ 4,00 — CPF com ≥ 450 pedidos/90 dias
    PEDIDOS_LIMITE_ALTO_VOLUME: int = 450   # Limite de pedidos (90 dias) para taxa reduzida

    # Regra de proteção para produtos baratos (taxa fixa ≤ 50% do preço)
    TAXA_FIXA_LIMITE_PROTECAO_PCT: float = 0.50   # máx 50% do valor do produto
    TAXA_FIXA_LIMITE_PROTECAO_VALOR: float = 10.00 # aplica proteção para produtos < R$ 10

    # -------------------------------------------------------------------------
    # FORMALIZAÇÃO OBRIGATÓRIA (CPF → CNPJ)
    # -------------------------------------------------------------------------
    FATURAMENTO_LIMITE_CPF_ANUAL: float = 81_000.00  # ≥ R$ 81 mil/ano → CNPJ obrigatório

    # -------------------------------------------------------------------------
    # COPARTICIPAÇÃO NO FRETE (integração via API — ex: Intelipost)
    # -------------------------------------------------------------------------
    FRETE_COPARTICIPACAO_VENDEDOR_PCT: float = 0.25   # 25% do valor do cupom de frete
    FRETE_COPARTICIPACAO_SHOPEE_PCT: float = 0.75     # 75% do valor do cupom de frete
    FRETE_COPARTICIPACAO_LIMITE_CUPOM: float = 40.00  # Desconto máximo do cupom = R$ 40

    # -------------------------------------------------------------------------
    # IMPOSTOS E EMBALAGENS
    # -------------------------------------------------------------------------
    IMPOSTO_SIMPLES_PCT: float = 0.05       # 5% Simples Nacional (faixa atual)
    CUSTO_EMBALAGEM_FBS: float = 0.50       # Envio Fulfillment (R$ 0,50)
    CUSTO_EMBALAGEM_CASA: float = 0.50      # Envio próprio (R$ 0,50)

    # -------------------------------------------------------------------------
    # CUSTOS DE ARMAZENAGEM FBS (Fulfillment By Shopee)
    # -------------------------------------------------------------------------
    CUSTO_DIARIO_FBS_PEQUENO: float = 0.007  # Até 500g
    CUSTO_DIARIO_FBS_MEDIO: float = 0.013    # De 500g a 2kg
    CUSTO_DIARIO_FBS_GRANDE: float = 0.047   # De 2kg a 5kg
    CUSTO_DIARIO_FBS_EXTRA_G: float = 0.107  # Acima de 5kg

    # -------------------------------------------------------------------------
    # MARGENS DE REFERÊNCIA
    # -------------------------------------------------------------------------
    MARGEM_MINIMA_VIAVEL: float = 0.12      # 12% — margem mínima para operar
    MARGEM_ALVO_ESCALA: float = 0.18        # 18% — margem alvo para escalar


# Instância pronta para uso
regras_shopee = RegrasShopee2026()
