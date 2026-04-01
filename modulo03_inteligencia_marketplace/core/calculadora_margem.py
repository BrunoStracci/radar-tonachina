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

    # --- Shopee: taxas por faixa de preço (vigência 01/03/2026) ---
    # Estrutura completa em: modulo01_configuracoes/taxas_e_limites_shopee_2026.py
    # Uso: regras_shopee.obter_faixa(preco) → (comissao_pct, tarifa_fixa)
    ADICIONAL_CAMPANHA_PCT = regras_shopee.ADICIONAL_CAMPANHA_DESTAQUE_PCT  # 2,5%
    CPF_ALTO_VOLUME_ADICIONAL = regras_shopee.CPF_ALTO_VOLUME_ADICIONAL_FIXO  # +R$3

    # --- Mercado Livre (lido do arquivo oficial) ---
    TAXAS_MERCADO_LIVRE = {
        "comissao_classico": regras_ml.COMISSAO_CLASSICO_PCT,  # 13% representativo (faixa 10-14%)
        "comissao_premium": regras_ml.COMISSAO_PREMIUM_PCT,  # 17% representativo (faixa 15-19%)
    }

    # --- Impostos e custos operacionais ---
    IMPOSTOS = {
        "simples_nacional": regras_shopee.IMPOSTO_SIMPLES_PCT,  # 5%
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

    def obter_taxas_marketplace(self, preco_venda: float = 0.0) -> Dict[str, float]:
        """
        Retorna taxas PERCENTUAIS do marketplace (não inclui tarifa fixa em R$).
        Para Shopee, a comissão depende da faixa de preço (sistema vigente desde 01/03/2026).

        Args:
            preco_venda: Preço de venda (obrigatório para Shopee, determina a faixa)
        """
        if self.marketplace == "shopee":
            comissao_pct, _ = regras_shopee.obter_faixa(preco_venda)
            return {"comissao": comissao_pct}
        elif self.marketplace == "mercadolivre":
            chave = "comissao_premium" if self.tipo_vendedor == "premium" else "comissao_classico"
            return {"comissao": self.TAXAS_MERCADO_LIVRE[chave]}
        else:
            return {}

    def calcular_taxa_fixa(
        self, preco_venda: float, cnpj: bool = False, cpf_alto_volume: bool = False
    ) -> float:
        """
        Retorna a tarifa fixa por item segundo a faixa de preço (vigência 01/03/2026).

        Regras:
          - CNPJ e CPF baixo volume: tarifa da faixa (R$4 / R$16 / R$20 / R$26)
          - CPF ≥ 450 pedidos/90 dias: tarifa da faixa + R$3 adicional
          - O parâmetro cnpj não altera o valor (faixas iguais para CNPJ e CPF)

        Args:
            preco_venda: Preço de venda do produto (determina a faixa)
            cnpj: Ignorado na estrutura vigente (faixas iguais para CNPJ/CPF)
            cpf_alto_volume: True se CPF com ≥ 450 pedidos nos últimos 90 dias
        """
        if self.marketplace == "shopee":
            _, tarifa_fixa = regras_shopee.obter_faixa(preco_venda)
            if cpf_alto_volume:
                tarifa_fixa += self.CPF_ALTO_VOLUME_ADICIONAL
            return tarifa_fixa
        elif self.marketplace == "mercadolivre":
            return regras_ml.obter_custo_fixo(preco_venda)
        return 0.0

    def calcular_comissao_valor(self, preco_venda: float, frete_gratis: bool = False) -> float:
        """
        Calcula o valor absoluto da comissão conforme a faixa de preço.
        O parâmetro frete_gratis é ignorado (Frete Grátis obrigatório desde 01/03/2026;
        já embutido nas alíquotas de cada faixa — sem teto de R$100).

        Args:
            preco_venda: Preço de venda do produto
            frete_gratis: Ignorado (mantido por compatibilidade)
        """
        comissao_pct, _ = regras_shopee.obter_faixa(preco_venda)
        return preco_venda * comissao_pct

    def calcular_taxas_totais(self, preco_venda: float = 0.0, frete_gratis: bool = False) -> float:
        """Calcula soma das taxas percentuais (comissão da faixa + impostos)."""
        taxas_mp = sum(self.obter_taxas_marketplace(preco_venda=preco_venda).values())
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
        frete_gratis: bool = False,
    ) -> float:
        """
        Calcula margem líquida após todas as taxas e custos.

        Args:
            custo: Preço de custo do produto no fornecedor
            preco_venda: Preço de venda no marketplace
            custo_embalagem: Custo de embalagem (None = usa padrão)
            cnpj: Informativo (faixas iguais para CNPJ/CPF desde 01/03/2026)
            cpf_alto_volume: True se CPF ≥ 450 pedidos/90 dias (+R$3 na tarifa)
            frete_gratis: Ignorado (Frete Grátis obrigatório desde 01/03/2026)
        """
        if preco_venda <= 0:
            return 0.0

        valor_comissao = self.calcular_comissao_valor(preco_venda)
        valor_impostos = preco_venda * sum(self.IMPOSTOS.values())
        taxa_fixa = self.calcular_taxa_fixa(preco_venda, cnpj, cpf_alto_volume)

        custo_emb = (
            custo_embalagem
            if custo_embalagem is not None
            else self.CUSTOS_OPERACIONAIS["embalagem"]
        )
        custos_fixos = custo_emb + self.CUSTOS_OPERACIONAIS["frete_fornecedor"]

        receita_liquida = preco_venda - valor_comissao - valor_impostos - taxa_fixa - custos_fixos
        lucro_liquido = receita_liquida - custo
        return lucro_liquido / preco_venda

    def calcular_preco_minimo(
        self,
        custo: float,
        margem_desejada: float = 0.15,
        custo_embalagem: Optional[float] = None,
        cpf_alto_volume: bool = False,
    ) -> float:
        """
        Calcula preço mínimo de venda para atingir a margem desejada.
        Para Shopee, itera pelas faixas de preço até encontrar um resultado consistente.

        Args:
            custo: Preço de custo do produto
            margem_desejada: Margem líquida desejada (ex: 0.15 = 15%)
            custo_embalagem: Custo de embalagem (opcional)
            cpf_alto_volume: True se CPF ≥ 450 pedidos/90 dias
        """
        custo_emb = (
            custo_embalagem
            if custo_embalagem is not None
            else self.CUSTOS_OPERACIONAIS["embalagem"]
        )
        custos_fixos_base = custo_emb + self.CUSTOS_OPERACIONAIS["frete_fornecedor"]
        impostos_pct = sum(self.IMPOSTOS.values())
        adicional = regras_shopee.CPF_ALTO_VOLUME_ADICIONAL_FIXO if cpf_alto_volume else 0.0

        if self.marketplace == "mercadolivre":
            comissao_pct = sum(self.obter_taxas_marketplace().values())
            denominador = 1 - comissao_pct - impostos_pct - margem_desejada
            if denominador <= 0:
                return float("inf")
            # Itera pelas faixas de custo fixo do ML
            ml_faixas = [
                (0.0, regras_ml.PRECO_LIMITE_REGRA_PROPORCIONAL),  # <R$12,50: 50% do preço
                (regras_ml.PRECO_LIMITE_REGRA_PROPORCIONAL, 29.00),  # R$12,50-R$29: R$6,25
                (29.00, 50.00),  # R$29-R$50: R$6,50
                (50.00, regras_ml.PRECO_LIMITE_SEM_CUSTO_FIXO),  # R$50-R$79: R$6,75
                (regras_ml.PRECO_LIMITE_SEM_CUSTO_FIXO, float("inf")),  # >= R$79: R$0
            ]
            for faixa_min, faixa_max in ml_faixas:
                custo_fixo_estimado = regras_ml.obter_custo_fixo(
                    (faixa_min + min(faixa_max, faixa_min + 1)) / 2
                    if faixa_max < float("inf")
                    else faixa_min + 1
                )
                preco = (custo + custos_fixos_base + custo_fixo_estimado) / denominador
                if faixa_min <= preco < faixa_max:
                    return preco
            # Fallback: sem custo fixo (produto >= R$79)
            return (custo + custos_fixos_base) / denominador
        elif self.marketplace != "shopee":
            comissao_pct = sum(self.obter_taxas_marketplace().values())
            denominador = 1 - comissao_pct - impostos_pct - margem_desejada
            return (custo + custos_fixos_base) / denominador if denominador > 0 else float("inf")

        faixas = [
            (
                0.0,
                regras_shopee.FAIXA1_LIMITE_MAX,
                regras_shopee.FAIXA1_COMISSAO_PCT,
                regras_shopee.FAIXA1_TARIFA_FIXA,
            ),
            (
                regras_shopee.FAIXA2_LIMITE_MIN,
                regras_shopee.FAIXA2_LIMITE_MAX,
                regras_shopee.FAIXA2_COMISSAO_PCT,
                regras_shopee.FAIXA2_TARIFA_FIXA,
            ),
            (
                regras_shopee.FAIXA3_LIMITE_MIN,
                regras_shopee.FAIXA3_LIMITE_MAX,
                regras_shopee.FAIXA3_COMISSAO_PCT,
                regras_shopee.FAIXA3_TARIFA_FIXA,
            ),
            (
                regras_shopee.FAIXA4_LIMITE_MIN,
                float("inf"),
                regras_shopee.FAIXA4_COMISSAO_PCT,
                regras_shopee.FAIXA4_TARIFA_FIXA,
            ),
        ]

        for faixa_min, faixa_max, comissao_pct, tarifa_fixa in faixas:
            tf = tarifa_fixa + adicional
            denominador = 1 - comissao_pct - impostos_pct - margem_desejada
            if denominador <= 0:
                continue
            preco = (custo + custos_fixos_base + tf) / denominador
            if faixa_min <= preco <= faixa_max:
                return preco

        # Fallback: usa Faixa 4
        tf = regras_shopee.FAIXA4_TARIFA_FIXA + adicional
        denominador = 1 - regras_shopee.FAIXA4_COMISSAO_PCT - impostos_pct - margem_desejada
        return (custo + custos_fixos_base + tf) / denominador if denominador > 0 else float("inf")

    def calcular_preco_competitivo(
        self, custo: float, preco_concorrente: float, margem_minima: float = 0.12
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
        self, custo: float, preco_venda: float, vendas_estimadas_mes: int = 10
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
        self, custo: float, preco_venda: float, custos_fixos_mensais: float = 0.0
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
            return float("inf")  # Nunca atinge equilíbrio

        quantidade_equilibrio = custos_fixos_mensais / lucro_unitario
        return int(quantidade_equilibrio) + 1

    def gerar_relatorio_margem(
        self,
        custo: float,
        preco_venda: float,
        cnpj: bool = False,
        cpf_alto_volume: bool = False,
        frete_gratis: bool = False,
    ) -> Dict[str, any]:
        """
        Gera relatório detalhado de margem.

        Args:
            custo: Preço de custo do produto
            preco_venda: Preço de venda
            cnpj: Informativo (faixas iguais para CNPJ/CPF desde 01/03/2026)
            cpf_alto_volume: True se CPF ≥ 450 pedidos/90 dias (+R$3 na tarifa)
            frete_gratis: Ignorado (Frete Grátis obrigatório desde 01/03/2026)
        """
        comissao_pct, tarifa_faixa = (
            regras_shopee.obter_faixa(preco_venda)
            if self.marketplace == "shopee"
            else (sum(self.obter_taxas_marketplace(preco_venda).values()), 0.0)
        )
        valor_comissao = preco_venda * comissao_pct
        valor_impostos = preco_venda * sum(self.IMPOSTOS.values())
        valor_taxa_fixa = self.calcular_taxa_fixa(preco_venda, cnpj, cpf_alto_volume)
        custo_embalagem = self.CUSTOS_OPERACIONAIS.get("embalagem", 0.50)

        custos_totais = valor_comissao + valor_impostos + valor_taxa_fixa + custo_embalagem
        receita_liquida = preco_venda - custos_totais
        lucro_liquido = receita_liquida - custo

        margem_bruta = self.calcular_margem_bruta(custo, preco_venda)
        margem_liquida = self.calcular_margem_liquida(
            custo, preco_venda, cnpj=cnpj, cpf_alto_volume=cpf_alto_volume
        )

        return {
            "preco_venda": preco_venda,
            "custo_produto": custo,
            "comissao": valor_comissao,
            "comissao_pct": comissao_pct,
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
            "viavel": margem_liquida >= regras_shopee.MARGEM_MINIMA_VIAVEL,
        }
