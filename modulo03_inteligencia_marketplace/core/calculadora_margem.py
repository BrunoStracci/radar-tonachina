"""
Calculadora de Margem
Calcula margens de lucro considerando todas as taxas dos marketplaces
"""

from typing import Dict, Optional


class CalculadoraMargem:
    """
    Calcula margem líquida considerando todas as taxas e impostos
    
    Suporta múltiplos marketplaces com estruturas de taxas diferentes.
    """
    
    # Taxas Shopee (variam por categoria, valores médios)
    TAXAS_SHOPEE = {
        "comissao": 0.14,  # 14% comissão (varia 12-20% por categoria)
        "taxa_pagamento": 0.02,  # 2% taxa de pagamento
        "taxa_servico": 0.01,  # 1% taxa de serviço
        "taxa_fixa": 7.00,  # R$ 7.00 por item vendido (CPF)
        "taxa_fixa_cnpj": 5.00,  # R$ 5.00 por item vendido (CNPJ)
    }
    
    # Limite de proteção para produtos baratos (taxa fixa máx = 50% do preço)
    REGRA_PROTECAO_TAXA_FIXA = 0.50  # 50% do valor do produto
    
    # Taxas Mercado Livre (variam por categoria e reputação)
    TAXAS_MERCADO_LIVRE = {
        "comissao_classico": 0.16,  # 16% para vendedores clássicos
        "comissao_premium": 0.13,  # 13% para vendedores premium
        "mercado_pago": 0.0499,  # 4.99% Mercado Pago
    }
    
    # Impostos (Simples Nacional - faixa média)
    IMPOSTOS = {
        "simples_nacional": 0.05,  # 5% (varia de 4% a 11.2% conforme faturamento)
        "icms_st": 0.0,  # Substituição tributária (quando aplicável)
    }
    
    # Custos operacionais estimados
    CUSTOS_OPERACIONAIS = {
        "embalagem": 0.50,  # R$ 0.50 por unidade (embalagem otimizada)
        "frete_fornecedor": 0.0,  # Geralmente grátis acima de valor mínimo
        "armazenagem_mensal": 0.0,  # Se usar fulfillment
    }
    
    def __init__(self, marketplace: str = "shopee", tipo_vendedor: str = "classico"):
        """
        Inicializa calculadora para marketplace específico
        
        Args:
            marketplace: "shopee" ou "mercadolivre"
            tipo_vendedor: "classico" ou "premium" (apenas para ML)
        """
        self.marketplace = marketplace.lower()
        self.tipo_vendedor = tipo_vendedor.lower()
    
    def obter_taxas_marketplace(self) -> Dict[str, float]:
        """Retorna taxas PERCENTUAIS do marketplace (não inclui taxa fixa em valor absoluto)"""
        if self.marketplace == "shopee":
            # Retorna apenas taxas percentuais (não taxa_fixa que é valor absoluto)
            return {
                "comissao": self.TAXAS_SHOPEE["comissao"],
                "taxa_pagamento": self.TAXAS_SHOPEE["taxa_pagamento"],
                "taxa_servico": self.TAXAS_SHOPEE["taxa_servico"],
            }
        elif self.marketplace == "mercadolivre":
            if self.tipo_vendedor == "premium":
                return {
                    "comissao": self.TAXAS_MERCADO_LIVRE["comissao_premium"],
                    "mercado_pago": self.TAXAS_MERCADO_LIVRE["mercado_pago"]
                }
            else:
                return {
                    "comissao": self.TAXAS_MERCADO_LIVRE["comissao_classico"],
                    "mercado_pago": self.TAXAS_MERCADO_LIVRE["mercado_pago"]
                }
        else:
            return {}
    
    def calcular_taxa_fixa(self, preco_venda: float, cnpj: bool = False) -> float:
        """
        Calcula taxa fixa por item vendido com regra de proteção
        
        Regra de Proteção: Para produtos abaixo de R$ 10,
        a taxa fixa nunca é maior que 50% do valor do produto
        
        Args:
            preco_venda: Preço de venda do produto
            cnpj: True se vendedor tem CNPJ (taxa menor)
        
        Returns:
            Valor da taxa fixa em R$
        """
        if self.marketplace != "shopee":
            return 0.0
        
        # Taxa base (CPF vs CNPJ)
        if cnpj:
            taxa_base = self.TAXAS_SHOPEE.get("taxa_fixa_cnpj", 5.00)
        else:
            taxa_base = self.TAXAS_SHOPEE.get("taxa_fixa", 7.00)
        
        # Aplica regra de proteção (máx 50% do preço)
        limite_protecao = preco_venda * self.REGRA_PROTECAO_TAXA_FIXA
        taxa_final = min(taxa_base, limite_protecao)
        
        return taxa_final
    
    def calcular_taxas_totais(self) -> float:
        """Calcula soma de todas as taxas percentuais (marketplace + impostos)"""
        taxas_mp = sum(self.obter_taxas_marketplace().values())
        taxas_impostos = sum(self.IMPOSTOS.values())
        return taxas_mp + taxas_impostos
    
    def calcular_margem_bruta(self, custo: float, preco_venda: float) -> float:
        """
        Calcula margem bruta (sem considerar taxas)
        
        Returns:
            Margem em decimal (ex: 0.30 = 30%)
        """
        if preco_venda <= 0:
            return 0.0
        
        lucro_bruto = preco_venda - custo
        margem_bruta = lucro_bruto / preco_venda
        return margem_bruta
    
    def calcular_margem_liquida(
        self, 
        custo: float, 
        preco_venda: float,
        custo_embalagem: Optional[float] = None,
        cnpj: bool = False
    ) -> float:
        """
        Calcula margem líquida após todas as taxas e custos
        
        Args:
            custo: Preço de custo do produto no fornecedor
            preco_venda: Preço de venda no marketplace
            custo_embalagem: Custo de embalagem (opcional, usa padrão se None)
            cnpj: True se vendedor tem CNPJ (afeta taxa fixa)
        
        Returns:
            Margem líquida em decimal (ex: 0.18 = 18%)
        """
        if preco_venda <= 0:
            return 0.0
        
        # Calcula taxas percentuais
        taxas_percentuais = self.calcular_taxas_totais()
        valor_taxas_percentuais = preco_venda * taxas_percentuais
        
        # Calcula taxa fixa (Shopee)
        taxa_fixa = self.calcular_taxa_fixa(preco_venda, cnpj)
        
        # Adiciona custos fixos
        custo_emb = custo_embalagem if custo_embalagem is not None else self.CUSTOS_OPERACIONAIS["embalagem"]
        custos_fixos = custo_emb + self.CUSTOS_OPERACIONAIS["frete_fornecedor"]
        
        # Calcula receita líquida (subtrai todas taxas e custos)
        receita_liquida = preco_venda - valor_taxas_percentuais - taxa_fixa - custos_fixos
        
        # Calcula lucro líquido
        lucro_liquido = receita_liquida - custo
        
        # Calcula margem líquida
        margem_liquida = lucro_liquido / preco_venda if preco_venda > 0 else 0.0
        
        return margem_liquida
    
    def calcular_preco_minimo(
        self, 
        custo: float, 
        margem_desejada: float = 0.15,
        custo_embalagem: Optional[float] = None
    ) -> float:
        """
        Calcula preço mínimo de venda para atingir margem desejada
        
        Args:
            custo: Preço de custo do produto
            margem_desejada: Margem líquida desejada (ex: 0.15 = 15%)
            custo_embalagem: Custo de embalagem (opcional)
        
        Returns:
            Preço mínimo de venda
        """
        taxas_percentuais = self.calcular_taxas_totais()
        custo_emb = custo_embalagem if custo_embalagem is not None else self.CUSTOS_OPERACIONAIS["embalagem"]
        custos_fixos = custo_emb + self.CUSTOS_OPERACIONAIS["frete_fornecedor"]
        
        # Fórmula: Preço = (Custo + Custos Fixos) / (1 - Taxas% - Margem Desejada)
        preco_minimo = (custo + custos_fixos) / (1 - taxas_percentuais - margem_desejada)
        
        return preco_minimo
    
    def calcular_preco_competitivo(
        self,
        custo: float,
        preco_concorrente: float,
        margem_minima: float = 0.12
    ) -> Optional[float]:
        """
        Calcula preço competitivo (ligeiramente abaixo do concorrente)
        mantendo margem mínima
        
        Args:
            custo: Preço de custo
            preco_concorrente: Preço do principal concorrente
            margem_minima: Margem mínima aceitável
        
        Returns:
            Preço sugerido ou None se não for viável
        """
        # Tenta preço 2% abaixo do concorrente
        preco_sugerido = preco_concorrente * 0.98
        
        # Verifica se mantém margem mínima
        margem_obtida = self.calcular_margem_liquida(custo, preco_sugerido)
        
        if margem_obtida >= margem_minima:
            return preco_sugerido
        
        # Se não for viável, calcula preço mínimo
        preco_minimo = self.calcular_preco_minimo(custo, margem_minima)
        
        # Se preço mínimo ainda for competitivo (até 5% acima do concorrente)
        if preco_minimo <= preco_concorrente * 1.05:
            return preco_minimo
        
        # Não é viável competir
        return None
    
    def calcular_roi(
        self,
        custo: float,
        preco_venda: float,
        vendas_estimadas_mes: int = 10
    ) -> float:
        """
        Calcula ROI (Return on Investment) mensal estimado
        
        Args:
            custo: Preço de custo unitário
            preco_venda: Preço de venda unitário
            vendas_estimadas_mes: Quantidade de vendas esperadas por mês
        
        Returns:
            ROI em decimal (ex: 0.50 = 50% de retorno)
        """
        margem_liquida = self.calcular_margem_liquida(custo, preco_venda)
        lucro_unitario = preco_venda * margem_liquida
        lucro_mensal = lucro_unitario * vendas_estimadas_mes
        investimento = custo * vendas_estimadas_mes
        
        if investimento <= 0:
            return 0.0
        
        roi = lucro_mensal / investimento
        return roi
    
    def calcular_ponto_equilibrio(
        self,
        custo: float,
        preco_venda: float,
        custos_fixos_mensais: float = 0.0
    ) -> int:
        """
        Calcula quantidade de vendas necessárias para ponto de equilíbrio
        
        Args:
            custo: Preço de custo unitário
            preco_venda: Preço de venda unitário
            custos_fixos_mensais: Custos fixos mensais (ex: anúncios)
        
        Returns:
            Quantidade de unidades para empatar
        """
        margem_liquida = self.calcular_margem_liquida(custo, preco_venda)
        lucro_unitario = preco_venda * margem_liquida
        
        if lucro_unitario <= 0:
            return float('inf')  # Nunca atinge equilíbrio
        
        quantidade_equilibrio = custos_fixos_mensais / lucro_unitario
        return int(quantidade_equilibrio) + 1
    
    def gerar_relatorio_margem(
        self,
        custo: float,
        preco_venda: float,
        cnpj: bool = False
    ) -> Dict[str, any]:
        """
        Gera relatório detalhado de margem
        
        Args:
            custo: Preço de custo do produto
            preco_venda: Preço de venda
            cnpj: True se vendedor tem CNPJ
        
        Returns:
            Dicionário com breakdown completo de custos e margens
        """
        taxas_mp = self.obter_taxas_marketplace()
        taxas_percentuais = self.calcular_taxas_totais()
        
        # Taxas percentuais
        valor_comissao = preco_venda * taxas_mp.get("comissao", 0.14)
        valor_taxa_pagamento = preco_venda * taxas_mp.get("taxa_pagamento", 0.02)
        valor_taxa_servico = preco_venda * taxas_mp.get("taxa_servico", 0.01)
        valor_impostos = preco_venda * sum(self.IMPOSTOS.values())
        
        # Taxa fixa (com regra de proteção)
        valor_taxa_fixa = self.calcular_taxa_fixa(preco_venda, cnpj)
        
        # Custos operacionais
        custo_embalagem = self.CUSTOS_OPERACIONAIS.get("embalagem", 0.50)
        
        # Totais
        valor_taxas_mp = valor_comissao + valor_taxa_pagamento + valor_taxa_servico
        custos_totais = valor_taxas_mp + valor_impostos + valor_taxa_fixa + custo_embalagem
        
        receita_liquida = preco_venda - custos_totais
        lucro_liquido = receita_liquida - custo
        
        margem_bruta = self.calcular_margem_bruta(custo, preco_venda)
        margem_liquida = self.calcular_margem_liquida(custo, preco_venda, cnpj=cnpj)
        
        return {
            "preco_venda": preco_venda,
            "custo_produto": custo,
            "comissao": valor_comissao,
            "taxa_pagamento": valor_taxa_pagamento,
            "taxa_servico": valor_taxa_servico,
            "taxa_fixa": valor_taxa_fixa,
            "impostos": valor_impostos,
            "embalagem": custo_embalagem,
            "taxas_marketplace": valor_taxas_mp,
            "custos_totais": custos_totais,
            "receita_liquida": receita_liquida,
            "lucro_liquido": lucro_liquido,
            "margem_bruta_percentual": margem_bruta * 100,
            "margem_liquida_percentual": margem_liquida * 100,
            "taxa_total_percentual": (custos_totais / preco_venda * 100) if preco_venda > 0 else 0,
            "viavel": margem_liquida >= 0.12
        }
