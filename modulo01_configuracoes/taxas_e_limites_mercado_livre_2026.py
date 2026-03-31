from dataclasses import dataclass

@dataclass(frozen=True)
class RegrasMercadoLivre2026:
    """
    Regras e taxas do Mercado Livre para 2026.
    Fontes: ML Seller Education Hub, gosmarter.com.br, koncili.com, joompulse.com (mar/2026)

    Mudanças de março/2026 (vigência 02/03/2026):
    - Reajuste de tabelas de frete (Mercado Envios / Flex)
    - Full: +7,6% armazenagem diária; +5% retirada; +5-10% coleta
    - Produtos < R$79 no Full: custo fixo → custo variável (peso + dimensões + preço)
    - Multa R$9/unidade por divergência de inventário >= 100%
    - +6,4% armazenagem para itens parados > 6 meses
    """

    # --- FILTROS DE SOURCING (Oceano Azul) ---
    DIAS_MAXIMOS_ANUNCIO: int = 60
    VENDAS_MINIMAS_EXIGIDAS: int = 300
    LIMITE_SATURACAO_PAGINA: int = 50

    # --- COMISSÕES POR TIPO DE ANÚNCIO ---
    # Fonte oficial ML: "Clássico entre 10% e 14%; Premium entre 15% e 19%"
    # Valor representativo (maioria das categorias; eletrônicos = ~13% Clássico)
    COMISSAO_CLASSICO_PCT: float = 0.13   # representativo; faixa real: 10%-14%
    COMISSAO_PREMIUM_PCT: float = 0.17    # representativo; faixa real: 15%-19%
    # Anúncio Grátis: 0% comissão; limitado a 10 anúncios, 1 unidade, 60 dias, baixa visibilidade

    # --- CUSTOS FIXOS POR UNIDADE VENDIDA (produtos abaixo de R$ 79) ---
    # Aplica-se a Clássico e Premium; acima de R$79 não há custo fixo
    # Abaixo de R$12,50: 50% do valor do produto (sem constante — calcular dinamicamente)
    PRECO_LIMITE_SEM_CUSTO_FIXO: float = 79.00    # acima disso: custo fixo = 0
    PRECO_LIMITE_REGRA_PROPORCIONAL: float = 12.50 # abaixo disso: custo fixo = 50% do preço
    CUSTO_FIXO_FAIXA_1: float = 6.25  # R$ 12,50 a R$ 29,00
    CUSTO_FIXO_FAIXA_2: float = 6.50  # R$ 29,01 a R$ 50,00
    CUSTO_FIXO_FAIXA_3: float = 6.75  # R$ 50,01 a R$ 78,99

    # Livros (categoria especial — custo fixo reduzido)
    CUSTO_FIXO_LIVROS_FAIXA_1: float = 3.00   # R$ 6,00 a R$ 29,00
    CUSTO_FIXO_LIVROS_FAIXA_2: float = 3.50   # R$ 29,01 a R$ 50,00
    CUSTO_FIXO_LIVROS_FAIXA_3: float = 4.00   # R$ 50,01 a R$ 79,00
    # Abaixo de R$6: 50% do valor (mesma regra proporcional)

    # --- MARGENS DE LUCRO ALVO ---
    MARGEM_FASE_1_TESTE: float = 0.00
    MARGEM_FASE_2_ESCALA: float = 0.12

    # --- IMPOSTOS E EMBALAGENS ---
    IMPOSTO_SIMPLES_PCT: float = 0.05      # Simples Nacional (faturamento atual)
    CUSTO_EMBALAGEM_FULL: float = 0.25     # Plástico/Etiqueta para envio Full
    CUSTO_EMBALAGEM_CASA: float = 0.40     # Caixa/Fita para envio próprio

    # --- FRETE GRÁTIS ---
    # Em produtos >= R$79, ML incentiva frete grátis com subsídio parcial
    # Custo real ao vendedor depende de: peso, dimensões, distância, reputação
    PRECO_MINIMO_FRETE_GRATIS: float = 79.00
    # MercadoLíderes têm desconto no custo do frete subsidiado

    # --- MERCADO ENVIOS FULL (armazenagem — pós-reajuste mar/2026) ---
    # +7,6% sobre valores de 2025 na armazenagem diária
    # Custo por unidade/dia (estimativa pós-reajuste; varia por peso/volume)
    FULL_ARMAZENAGEM_ATE_500G_DIA: float = 0.012      # ~R$ 0,012/unidade/dia
    FULL_ARMAZENAGEM_500G_A_2KG_DIA: float = 0.022    # ~R$ 0,022/unidade/dia
    FULL_ARMAZENAGEM_2KG_A_5KG_DIA: float = 0.075     # ~R$ 0,075/unidade/dia
    FULL_ARMAZENAGEM_ACIMA_5KG_DIA: float = 0.170     # ~R$ 0,170/unidade/dia
    DIAS_PARA_ESTOQUE_PROLONGADO: int = 180            # 6 meses → +6,4% na armazenagem
    MULTA_ESTOQUE_DIVERGENTE_UNIDADE: float = 9.00     # divergência >= 100% entre real/declarado
    REAJUSTE_RETIRADA_FULL_PCT: float = 0.05           # +5% na retirada de estoque (mar/2026)

    # --- PRAZOS DE PAGAMENTO ---
    # Envio com Mercado Envios + MercadoLíder: 11 dias após confirmação de entrega
    # Envio com Mercado Envios + vendedor comum (comprador confirmou): 5 dias
    # Envio com Mercado Envios + vendedor comum (sem confirmação): 28 dias
    # Entrega em mãos / envio próprio MercadoLíder: 11 dias após recebimento
    # Entrega em mãos / envio próprio comum: 28 dias (ou 5 dias com confirmação)
    PRAZO_PAGAMENTO_MERCADOLIDER_DIAS: int = 11
    PRAZO_PAGAMENTO_COMUM_COM_CONFIRMACAO_DIAS: int = 5
    PRAZO_PAGAMENTO_COMUM_SEM_CONFIRMACAO_DIAS: int = 28

    # --- REPUTAÇÃO (TERMÔMETRO) ---
    # Avaliação: últimos 3 meses OU últimas 60 vendas (o que acontecer primeiro)
    # Ativa após a 5ª entrega concluída
    # Critérios para manter reputação VERDE:
    REPUTACAO_VERDE_MAX_RECLAMACOES_PCT: float = 0.03   # <= 3%
    REPUTACAO_VERDE_MAX_CANCELAMENTOS_PCT: float = 0.025 # <= 2,5%
    REPUTACAO_VERDE_MAX_ATRASOS_PCT: float = 0.03        # <= 3%
    # Cores (melhor → pior): verde_escuro, verde_claro, amarelo, laranja, vermelho

    # --- MERCADOLÍDER ---
    # Requisitos base (todos obrigatórios):
    # - Reputação verde escuro
    # - Cadastro >= 4 meses
    # - < 1% de vendas com reclamações
    # - < 0,5% de reclamações mediadas pelo ML
    # - < 0,5% de vendas canceladas
    # - < 6% de envios atrasados
    ML_LIDER_MAX_RECLAMACOES_PCT: float = 0.01
    ML_LIDER_MAX_RECLAMACOES_MEDIADAS_PCT: float = 0.005
    ML_LIDER_MAX_CANCELAMENTOS_PCT: float = 0.005
    ML_LIDER_MAX_ATRASOS_PCT: float = 0.06

    # MercadoLíder Gold (últimos 3 meses):
    ML_GOLD_MIN_VENDAS: int = 575
    ML_GOLD_MIN_FATURAMENTO: float = 118_400.00

    # MercadoLíder Platinum (últimos 3 meses):
    ML_PLATINUM_MIN_VENDAS: int = 1_725
    ML_PLATINUM_MIN_FATURAMENTO: float = 296_000.00

    # Benefícios MercadoLíder: desconto no frete grátis, atendimento prioritário,
    # maior visibilidade nos anúncios, prazo de pagamento reduzido (11 dias)

    # --- MERCADO ADS ---
    # Product Ads: CPC (paga por clique); aparece em destaque nos resultados de busca
    # Display Ads: banners visuais; branding e campanhas sazonais
    # Brand Ads: exclusivo Lojas Oficiais; CPC com foco institucional
    # Retargeting: reimpacto de visitantes que não concluíram a compra
    # KPIs: CTR (cliques/impressões), CPC, ACOS (investimento/receita ads), TACOS (investimento/receita total)
    # Regra de ouro: ACOS < margem bruta para não vender no prejuízo

    # --- MINHA PÁGINA (ex-Mercado Shops, vigência 2026) ---
    MINHA_PAGINA_MENSALIDADE: float = 99.00  # R$ 99/mês

    # --- IDENTIFICADORES ---
    EXTENSAO_AVANTPRO_ID: str = "jdefnfmbnchmnjkcknaadaddgjbgephh"

    def obter_custo_fixo(self, preco_venda: float, livros: bool = False) -> float:
        """
        Retorna o custo fixo por unidade vendida conforme faixa de preço.

        Regras (produtos gerais):
        - Acima de R$79,00: sem custo fixo (R$0)
        - R$50,01 a R$79,00: R$6,75
        - R$29,01 a R$50,00: R$6,50
        - R$12,50 a R$29,00: R$6,25
        - Abaixo de R$12,50: 50% do valor do produto

        Para livros: faixas reduzidas específicas.
        """
        if preco_venda >= self.PRECO_LIMITE_SEM_CUSTO_FIXO:
            return 0.0
        if livros:
            if preco_venda < 6.00:
                return preco_venda * 0.50
            elif preco_venda <= 29.00:
                return self.CUSTO_FIXO_LIVROS_FAIXA_1
            elif preco_venda <= 50.00:
                return self.CUSTO_FIXO_LIVROS_FAIXA_2
            else:
                return self.CUSTO_FIXO_LIVROS_FAIXA_3
        else:
            if preco_venda < self.PRECO_LIMITE_REGRA_PROPORCIONAL:
                return preco_venda * 0.50
            elif preco_venda <= 29.00:
                return self.CUSTO_FIXO_FAIXA_1
            elif preco_venda <= 50.00:
                return self.CUSTO_FIXO_FAIXA_2
            else:
                return self.CUSTO_FIXO_FAIXA_3


# Instância pronta para uso
regras_ml = RegrasMercadoLivre2026()
