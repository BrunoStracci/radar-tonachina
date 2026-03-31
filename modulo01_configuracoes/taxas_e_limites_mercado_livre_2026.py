from dataclasses import dataclass

@dataclass(frozen=True)
class RegrasMercadoLivre2026:
    # --- FILTROS DE SOURCING (Oceano Azul) ---
    DIAS_MAXIMOS_ANUNCIO: int = 60
    VENDAS_MINIMAS_EXIGIDAS: int = 300
    LIMITE_SATURACAO_PAGINA: int = 50
    
    # --- TAXAS E COMISSÕES (Atualizado 2026) ---
    COMISSAO_CLASSICO_PCT: float = 0.17
    COMISSAO_PREMIUM_PCT: float = 0.18
    
    # --- MARGENS DE LUCRO ALVO ---
    MARGEM_FASE_1_TESTE: float = 0.00
    MARGEM_FASE_2_ESCALA: float = 0.12
    
    # --- CUSTOS FIXOS (< R$ 79) ---
    CUSTO_FIXO_FAIXA_1: float = 6.25  # Produtos de R$ 12,50 a R$ 29,00
    CUSTO_FIXO_FAIXA_2: float = 6.50  # Produtos de R$ 29,01 a R$ 50,00
    CUSTO_FIXO_FAIXA_3: float = 6.75  # Produtos de R$ 50,01 a R$ 78,99
    
    # --- IMPOSTOS E EMBALAGENS ---
    IMPOSTO_SIMPLES_PCT: float = 0.05      # 5% de Simples Nacional (faturamento atual)
    CUSTO_EMBALAGEM_FULL: float = 0.25     # Plástico/Etiqueta para envio Full
    CUSTO_EMBALAGEM_CASA: float = 0.40     # Caixa/Fita para envio próprio
    
    # --- CUSTOS DE ARMAZENAGEM FULL (Regras Baseadas em Dimensão) ---
    CUSTO_MENSAL_M3_FULL: float = 40.00    # Base média ML: R$ 40,00 por metro cúbico (m³) ao mês
    DIAS_PARA_ESTOQUE_PROLONGADO: int = 120 # 4 meses para ativação da multa de "estoque encalhado"
    MULTA_ESTOQUE_PROLONGADO_UNIDADE: float = 1.00 # Multa mensal por unidade após o prazo
    
    # Nota Arquitetural: O Módulo 4 (Financeiro) usará as medidas extraídas do fornecedor 
    # (Comprimento x Largura x Altura) * CUSTO_MENSAL_M3_FULL para descontar 1 mês de 
    # armazenagem da margem de lucro antes da aprovação do Lead.
    
    # --- IDENTIFICADORES ---
    EXTENSAO_AVANTPRO_ID: str = "jdefnfmbnchmnjkcknaadaddgjbgephh"

# Instância pronta para uso
regras_ml = RegrasMercadoLivre2026()
