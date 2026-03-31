from dataclasses import dataclass

@dataclass(frozen=True)
class RegrasShopee2026:
    # --- FILTROS DE SOURCING ---
    DIAS_MAXIMOS_ANUNCIO: int = 60
    VENDAS_MINIMAS_EXIGIDAS: int = 200     
    
    # --- TAXAS E COMISSÕES (Validado 2026) ---
    COMISSAO_PADRAO_PCT: float = 0.14      # 14% (Sem Programa de Frete Grátis)
    COMISSAO_FRETE_GRATIS_PCT: float = 0.20 # 20% (Com Programa de Frete Grátis - Foco Principal)
    
    # --- TAXA FIXA POR ITEM (Diferenciada por tipo de cadastro) ---
    TAXA_FIXA_CPF: float = 7.00            # R$ 7,00 para CPF
    TAXA_FIXA_CNPJ: float = 5.00           # R$ 5,00 para CNPJ
    TAXA_FIXA_LIMITE_PROTECAO_PCT: float = 0.50  # Regra de proteção: máx 50% do preço para produtos < R$ 10
    TAXA_FIXA_LIMITE_PROTECAO_VALOR: float = 10.00  # Limite de preço para aplicar proteção
    
    # --- IMPOSTOS E EMBALAGENS ---
    IMPOSTO_SIMPLES_PCT: float = 0.05      # 5% de Simples Nacional
    CUSTO_EMBALAGEM_FBS: float = 0.50      # Envio Full (R$ 0,50)
    CUSTO_EMBALAGEM_CASA: float = 0.50     # Envio Próprio (R$ 0,50)
    
    # --- CUSTOS DE ARMAZENAGEM FBS (Fulfillment By Shopee) ---
    CUSTO_DIARIO_FBS_PEQUENO: float = 0.007 # Até 500g
    CUSTO_DIARIO_FBS_MEDIO: float = 0.013   # De 500g a 2kg
    CUSTO_DIARIO_FBS_GRANDE: float = 0.047  # De 2kg a 5kg
    CUSTO_DIARIO_FBS_EXTRA_G: float = 0.107 # Acima de 5kg

# Instância pronta para uso
regras_shopee = RegrasShopee2026()
