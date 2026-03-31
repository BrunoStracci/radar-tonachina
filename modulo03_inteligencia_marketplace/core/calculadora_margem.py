"""
Calculadora de Margem
Calcula margens de lucro considerando todas as taxas dos marketplaces
"""

import sys
from pathlib import Path
from typing import Dict, Optional

ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))

from modulo01_configuracoes.taxas_e_limites_shopee_2026 import regras_shopee
from modulo01_configuracoes.taxas_e_limites_mercado_livre_2026 import regras_ml


class CalculadoraMargem:
    """
    Calcula margem líquida considerando todas as taxas e impostos.
    Fonte única de verdade: modulo01_configuracoes/taxas_e_limites_*.py
    """

    # --- Shopee (lido do arquivo oficial) ---
    TAXAS_SHOPEE = {
        "comissao": regras_shopee.COMISSAO_PADRAO_PCT,                      # 14%
        "comissao_frete_gratis": regras_shopee.COMISSAO_FRETE_GRATIS_PCT,   # 20%
        "adicional_campanha": regras_shopee.ADICIONAL_CAMPANHA_DESTAQUE_PCT, # 2,5%
        "taxa_fixa": regras_shopee.TAXA_FIXA_CPF,                           # R$ 7,00 (CPF baixo vol)
        "taxa_fixa_cpf_alto_volume": regras_shopee.TAXA_FIXA_CPF_ALTO_VOLUME, # R$ 4,00 (CPF ≥450)
        "taxa_fixa_cnpj": regras_shopee.TAXA_FIXA_CNPJ,                     # R$ 5,00 (CNPJ)
        "comissao_limite_maximo": regras_shopee.COMISSAO_LIMITE_MAXIMO_VALOR, # R$ 100,00
    }

    REGRA_PROTECAO_TAXA_FIXA = regras_shopee.TAXA_FIXA_LIMITE_PROTECAO_PCT  # 50%

    # --- Mercado Livre (lido do arquivo oficial) ---
    TAXAS_MERCADO_LIVRE = {
        "comissao_classico": regras_ml.COMISSAO_CLASSICO_PCT,    # 17%
        "comissao_premium": regras_ml.COMISSAO_PREMIUM_PCT,      # 18%
    }

    # --- Impostos e custos operacionais ---
    IMPOSTOS = {
        "simples_nacional": regras_shopee.IMPOSTO_SIMPLES_PCT,   # 5%
        "icms_st": 0.0,
    }

    CUSTOS_OPERACIONAIS = {
        "embalagem": regras_shopee.CUSTO_EMBALAGEM_CASA,  # R$ 0,50
        "frete_fornecedor": 0.0,
        "armazenagem_mensal": 0.0,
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
    
    def obter_taxas_marketplace(self, frete_gratis: bool = False) -> Dict[str, float]:
        """
        Retorna taxas PERCENTUAIS do marketplace (não inclui taxa fixa em R$).

        Args:
            frete_gratis: Se True, usa comissão do Programa Frete Grátis Shopee (20%)
        """
        if self.marketplace == "shopee":
            chave_comissao = "comissao_frete_gratis" if frete_gratis else "comissao"
            return {
                "comissao": self.TAXAS_SHOPEE[chave_comissao],
            }
        elif self.marketplace == "mercadolivre":
            chave = "comissao_premium" if self.tipo_vendedor == "premium" else "comissao_classico"
            return {
                "comissao": self.TAXAS_MERCADO_LIVRE[chave],
            }
        else:
            return {}
    
    def calcular_taxa_fixa(self, preco_venda: float, cnpj: bool = False,
                           cpf_alto_volume: bool = False) -> float:
        """
        Calcula taxa fixa por item vendido com regra de proteção.

        Regras 2026:
          - CNPJ: R$ 5,00
          - CPF < 450 pedidos/90 dias: R$ 7,00
          - CPF ≥ 450 pedidos/90 dias: R$ 4,00
          - Regra de Proteção: para produtos < R$ 10, taxa ≤ 50% do preço

        Args:
            preco_venda: Preço de venda do produto
            cnpj: True se vendedor tem CNPJ
            cpf_alto_volume: True se CPF com ≥ 450 pedidos nos últimos 90 dias
        """
        if self.marketplace != "shopee":
            return 0.0

        if cnpj:
            taxa_base = self.TAXAS_SHOPEE["taxa_fixa_cnpj"]       # R$ 5,00
        elif cpf_alto_volume:
            taxa_base = self.TAXAS_SHOPEE["taxa_fixa_cpf_alto_volume"]  # R$ 4,00
        else:
            taxa_base = self.TAXAS_SHOPEE["taxa_fixa"]             # R$ 7,00

        # Regra de proteção: taxa ≤ 50% do preço para produtos baratos
        limite_protecao = preco_venda * self.REGRA_PROTECAO_TAXA_FIXA
        return min(taxa_base, limite_protecao)
    
    def calcular_comissao_valor(self, preco_venda: float, frete_gratis: bool = False) -> float:
        """
        Calcula o valor absoluto da comissão, respeitando o teto de R$ 100,00.

        Args:
            preco_venda: Preço de venda do produto
            frete_gratis: Se True, aplica comissão do Programa Frete Grátis (20%)
        """
        taxas_mp = self.obter_taxas_marketplace(frete_gratis=frete_gratis)
        comissao_percentual = taxas_mp.get("comissao", 0.0)
        comissao_valor = preco_venda * comissao_percentual
        teto = self.TAXAS_SHOPEE.get("comissao_limite_maximo", float('inf'))
        return min(comissao_valor, teto)

    def calcular_taxas_totais(self, frete_gratis: bool = False) -> float:
        """Calcula soma de todas as taxas percentuais (marketplace + impostos)"""
        taxas_mp = sum(self.obter_taxas_marketplace(frete_gratis=frete_gratis).values())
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
        cnpj: bool = False,
        cpf_alto_volume: bool = False,
        frete_gratis: bool = False
    ) -> float:
        """
        Calcula margem líquida após todas as taxas e custos.

        Args:
            custo: Preço de custo do produto no fornecedor
            preco_venda: Preço de venda no marketplace
            custo_embalagem: Custo de embalagem (None = usa padrão)
            cnpj: True se vendedor tem CNPJ (taxa fixa R$ 5)
            cpf_alto_volume: True se CPF ≥ 450 pedidos/90 dias (taxa fixa R$ 4)
            frete_gratis: True se participante do Programa Frete Grátis (+6%)
        """
        if preco_venda <= 0:
            return 0.0

        # Comissão com teto de R$ 100
        valor_comissao = self.calcular_comissao_valor(preco_venda, frete_gratis)

        # Impostos sobre valor de venda
        valor_impostos = preco_venda * sum(self.IMPOSTOS.values())

        # Taxa fixa (regras CPF/CNPJ/alto volume)
        taxa_fixa = self.calcular_taxa_fixa(preco_venda, cnpj, cpf_alto_volume)

        # Custos fixos operacionais
        custo_emb = custo_embalagem if custo_embalagem is not None else self.CUSTOS_OPERACIONAIS["embalagem"]
        custos_fixos = custo_emb + self.CUSTOS_OPERACIONAIS["frete_fornecedor"]

        receita_liquida = preco_venda - valor_comissao - valor_impostos - taxa_fixa - custos_fixos
        lucro_liquido = receita_liquida - custo
        return lucro_liquido / preco_venda
    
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
        cnpj: bool = False,
        cpf_alto_volume: bool = False,
        frete_gratis: bool = False
    ) -> Dict[str, any]:
        """
        Gera relatório detalhado de margem.

        Args:
            custo: Preço de custo do produto
            preco_venda: Preço de venda
            cnpj: True se vendedor tem CNPJ (taxa fixa R$ 5)
            cpf_alto_volume: True se CPF ≥ 450 pedidos/90 dias (taxa fixa R$ 4)
            frete_gratis: True se participante do Programa Frete Grátis (+6% comissão)
        """
        valor_comissao = self.calcular_comissao_valor(preco_venda, frete_gratis)
        valor_impostos = preco_venda * sum(self.IMPOSTOS.values())
        valor_taxa_fixa = self.calcular_taxa_fixa(preco_venda, cnpj, cpf_alto_volume)
        custo_embalagem = self.CUSTOS_OPERACIONAIS.get("embalagem", 0.50)

        custos_totais = valor_comissao + valor_impostos + valor_taxa_fixa + custo_embalagem
        receita_liquida = preco_venda - custos_totais
        lucro_liquido = receita_liquida - custo

        margem_bruta = self.calcular_margem_bruta(custo, preco_venda)
        margem_liquida = self.calcular_margem_liquida(
            custo, preco_venda, cnpj=cnpj,
            cpf_alto_volume=cpf_alto_volume, frete_gratis=frete_gratis
        )

        return {
            "preco_venda": preco_venda,
            "custo_produto": custo,
            "comissao": valor_comissao,
            "taxa_fixa": valor_taxa_fixa,
            "impostos": valor_impostos,
            "embalagem": custo_embalagem,
            "taxas_marketplace": valor_comissao,
            "custos_totais": custos_totais,
            "receita_liquida": receita_liquida,
            "lucro_liquido": lucro_liquido,
            "margem_bruta_percentual": margem_bruta * 100,
            "margem_liquida_percentual": margem_liquida * 100,
            "taxa_total_percentual": (custos_totais / preco_venda * 100) if preco_venda > 0 else 0,
            "viavel": margem_liquida >= regras_shopee.MARGEM_MINIMA_VIAVEL
        }
