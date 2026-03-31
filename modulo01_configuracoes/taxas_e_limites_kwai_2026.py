from dataclasses import dataclass

@dataclass(frozen=True)
class RegrasKwaiShop2026:
    # --- FILTROS DE SOURCING (Virais rápidos) ---
    DIAS_MAXIMOS_ANUNCIO: int = 45         
    VENDAS_MINIMAS_EXIGIDAS: int = 150     
    
    # --- TAXAS E COMISSÕES (Validado 2026) ---
    COMISSAO_PADRAO_PCT: float = 0.20      # 20% (Regra base pós-carência de 45 dias)
    TAXA_FIXA_POR_ITEM: float = 4.00       # R$ 4,00 fixo
    COMISSAO_AFILIADO_PCT: float = 0.10    # 10% reservados para criadores de conteúdo (Marketing)
    
    # --- IMPOSTOS E EMBALAGENS ---
    IMPOSTO_SIMPLES_PCT: float = 0.05      
    CUSTO_EMBALAGEM_CASA: float = 0.40     
    
    # --- FULFILLMENT E LOGÍSTICA ---
    # Kwai não possui Fulfillment próprio no Brasil. Custo de armazenagem de terceiros/próprio.
    POSSUI_FULFILLMENT_PROPRIO: bool = False

# Instância pronta para uso
regras_kwai = RegrasKwaiShop2026()
