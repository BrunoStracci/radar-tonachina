"""
Sugestor de Preço - Algoritmo Ótimo

Calcula preço ideal baseado em:
- Dados de mercado (concorrentes)
- Custos do produto
- Margem desejada
- Posicionamento estratégico
"""

from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass
from enum import Enum

from modulo03_inteligencia_marketplace.services.coletor_preco import DadosMercado
from modulo03_inteligencia_marketplace.services.analise_mercado import (
    AnalisadorMercado,
    AnalisePreco
)
from modulo03_inteligencia_marketplace.core.logger import get_logger

logger = get_logger(__name__)


class EstrategiaPreco(Enum):
    """Estratégias de precificação disponíveis"""
    MAXIMIZAR_MARGEM = "maximizar_margem"
    MAXIMIZAR_VOLUME = "maximizar_volume"
    PRECO_COMPETITIVO = "preco_competitivo"
    PRECO_MEDIO_MERCADO = "preco_medio_mercado"
    PENETRACAO = "penetracao"
    SKIMMING = "skimming"


@dataclass
class SugestaoPreco:
    """Sugestão completa de preço"""
    preco_sugerido: float
    preco_minimo: float
    preco_maximo: float
    margem_bruta: float
    margem_liquida: float
    lucro_estimado: float
    estrategia: str
    posicao_mercado: str
    confianca: float
    justificativa: str
    riscos: List[str]
    proximos_passos: List[str]


class CalculadoraMargem:
    """
    Calcula margens e impostos
    """
    
    # Taxas típicas por marketplace (ajustar conforme necessário)
    TAXAS_MARKETPLACE = {
        "shopee": {
            "taxa_comissao": 0.14,  # 14%
            "taxa_transacao": 0.04,  # 4%
            "taxa_envio": 0.0,  # Variável
        },
        "mercado_livre": {
            "taxa_comissao": 0.16,  # 16%
            "taxa_transacao": 0.0499,  # ~5%
            "taxa_envio": 0.0,
        }
    }
    
    IMPOSTO_PADRAO = 0.10  # 10% simplificado (ajustar por regime tributário)
    
    @classmethod
    def calcular_preco_minimo(
        cls,
        custo_produto: float,
        custo_operacional: float,
        margem_minima_desejada: float,
        marketplace: str = "mercado_livre"
    ) -> float:
        """
        Calcula preço mínimo para atingir margem mínima
        
        Fórmula: 
        preco_minimo = (custo_produto + custo_operacional) / (1 - margem - taxas)
        """
        taxas = cls.TAXAS_MARKETPLACE.get(marketplace, cls.TAXAS_MARKETPLACE["mercado_livre"])
        taxa_total = sum(taxas.values()) + cls.IMPOSTO_PADRAO
        
        custo_total = custo_produto + custo_operacional
        denominador = 1 - margem_minima_desejada - taxa_total
        
        if denominador <= 0:
            logger.warning("Margem + taxas > 100% - impossível calcular preço mínimo")
            return custo_total * 2  # Fallback
        
        preco_minimo = custo_total / denominador
        
        return round(preco_minimo, 2)
    
    @classmethod
    def calcular_margem(
        cls,
        preco_venda: float,
        custo_produto: float,
        custo_operacional: float,
        marketplace: str = "mercado_livre"
    ) -> Dict[str, float]:
        """Calcula margens detalhadas"""
        taxas = cls.TAXAS_MARKETPLACE.get(marketplace, cls.TAXAS_MARKETPLACE["mercado_livre"])
        taxa_total = sum(taxas.values()) + cls.IMPOSTO_PADRAO
        
        receita_bruta = preco_venda
        custo_total = custo_produto + custo_operacional
        
        taxas_valor = preco_venda * taxa_total
        lucro_bruto = receita_bruta - custo_total - taxas_valor
        
        margem_bruta = ((receita_bruta - custo_total) / receita_bruta) * 100
        margem_liquida = (lucro_bruto / receita_bruta) * 100
        
        return {
            "margem_bruta_percentual": round(margem_bruta, 2),
            "margem_liquida_percentual": round(margem_liquida, 2),
            "lucro_unitario": round(lucro_bruto, 2),
            "taxas_totais": round(taxas_valor, 2),
            "custo_total": round(custo_total, 2)
        }


class SugestorPreco:
    """
    Algoritmo de sugestão de preço ótimo
    
    Considera múltiplos fatores para sugerir o melhor preço:
    - Custos (produto + operacional)
    - Concorrência (preços de mercado)
    - Estratégia (margem vs volume)
    - Posicionamento (premium, médio, econômico)
    """
    
    def __init__(self):
        self.analisador = AnalisadorMercado()
        self.calculadora = CalculadoraMargem()
    
    def sugerir_preco(
        self,
        custo_produto: float,
        dados_mercado: DadosMercado,
        estrategia: EstrategiaPreco = EstrategiaPreco.PRECO_MEDIO_MERCADO,
        margem_minima_desejada: float = 0.15,
        margem_ideal: float = 0.25,
        custo_operacional: float = 0.0,
        marketplace: str = "mercado_livre",
        meu_preco_atual: Optional[float] = None
    ) -> SugestaoPreco:
        """
        Sugere preço ótimo baseado na estratégia escolhida
        
        Args:
            custo_produto: Custo de aquisição do produto
            dados_mercado: Dados de preços de concorrentes
            estrategia: Estratégia de precificação
            margem_minima_desejada: Margem mínima aceitável (0-1)
            margem_ideal: Margem ideal desejada (0-1)
            custo_operacional: Custos adicionais (frete, embalagem, etc)
            marketplace: Marketplace de venda
            meu_preco_atual: Preço atual (se houver)
            
        Returns:
            SugestaoPreco completa
        """
        # Calcula preço mínimo viável
        preco_minimo_viavel = self.calculadora.calcular_preco_minimo(
            custo_produto,
            custo_operacional,
            margem_minima_desejada,
            marketplace
        )
        
        # Se não tem dados de mercado, usa apenas custo + margem mínima
        if dados_mercado.numero_concorrentes == 0:
            margens = self.calculadora.calcular_margem(
                preco_minimo_viavel * (1 + margem_ideal),
                custo_produto,
                custo_operacional,
                marketplace
            )
            
            return SugestaoPreco(
                preco_sugerido=preco_minimo_viavel * (1 + margem_ideal),
                preco_minimo=preco_minimo_viavel,
                preco_maximo=preco_minimo_viavel * 2,
                margem_bruta=margens["margem_bruta_percentual"],
                margem_liquida=margens["margem_liquida_percentual"],
                lucro_estimado=margens["lucro_unitario"],
                estrategia=estrategia.value,
                posicao_mercado="sem_dados_concorrencia",
                confianca=30.0,
                justificativa="Sem dados de concorrência. Preço baseado em custo + margem desejada.",
                riscos=["Falta de visibilidade de mercado pode levar a preço não competitivo"],
                proximos_passos=["Coletar preços de concorrentes para refinar sugestão"]
            )
        
        # Calcula preço baseado na estratégia
        if estrategia == EstrategiaPreco.MAXIMIZAR_MARGEM:
            preco_sugerido = self._estrategia_maximizar_margem(
                dados_mercado, margem_ideal, preco_minimo_viavel
            )
            
        elif estrategia == EstrategiaPreco.MAXIMIZAR_VOLUME:
            preco_sugerido = self._estrategia_maximizar_volume(
                dados_mercado, preco_minimo_viavel
            )
            
        elif estrategia == EstrategiaPreco.PRECO_COMPETITIVO:
            preco_sugerido = self._estrategia_preco_competitivo(
                dados_mercado, margem_minima_desejada, preco_minimo_viavel
            )
            
        elif estrategia == EstrategiaPreco.PENETRACAO:
            preco_sugerido = self._estrategia_penetracao(
                dados_mercado, preco_minimo_viavel
            )
            
        elif estrategia == EstrategiaPreco.SKIMMING:
            preco_sugerido = self._estrategia_skimming(
                dados_mercado, margem_ideal
            )
            
        else:  # PRECO_MEDIO_MERCADO (default)
            preco_sugerido = self._estrategia_preco_medio(
                dados_mercado, margem_minima_desejada, margem_ideal, preco_minimo_viavel
            )
        
        # Garante que está acima do mínimo viável
        preco_sugerido = max(preco_sugerido, preco_minimo_viavel)
        
        # Calcula margens
        margens = self.calculadora.calcular_margem(
            preco_sugerido, custo_produto, custo_operacional, marketplace
        )
        
        # Analisa posição no mercado
        analise_posicao = self.analisador.analisar_posicao_preco(
            preco_sugerido, dados_mercado
        )
        
        # Gera insights
        insights = self.analisador.gerar_insights(
            preco_sugerido, custo_produto, dados_mercado
        )
        
        # Calcula confiança
        confianca = self._calcular_confianca(
            dados_mercado, estrategia, margens["margem_liquida_percentual"],
            margem_minima_desejada * 100
        )
        
        # Define preço máximo recomendado (até 20% acima do mínimo de mercado)
        preco_maximo = max(
            preco_sugerido * 1.1,
            dados_mercado.preco_maximo * 0.9
        )
        
        # Cria justificativa
        justificativa = self._gerar_justificativa(
            estrategia, dados_mercado, analise_posicao, margens
        )
        
        return SugestaoPreco(
            preco_sugerido=round(preco_sugerido, 2),
            preco_minimo=round(preco_minimo_viavel, 2),
            preco_maximo=round(preco_maximo, 2),
            margem_bruta=margens["margem_bruta_percentual"],
            margem_liquida=margens["margem_liquida_percentual"],
            lucro_estimado=margens["lucro_unitario"],
            estrategia=estrategia.value,
            posicao_mercado=analise_posicao["posicao"],
            confianca=round(confianca, 1),
            justificativa=justificativa,
            riscos=insights["riscos"],
            proximos_passos=insights["recomendacoes"]
        )
    
    def _estrategia_maximizar_margem(
        self,
        dados_mercado: DadosMercado,
        margem_desejada: float,
        preco_minimo: float
    ) -> float:
        """Estratégia: Preço mais alto possível mantendo competitividade"""
        # Preço base: percentil 75 (mais alto que 75% dos concorrentes)
        precos = sorted([p.preco for p in dados_mercado.precos])
        idx_75 = int(len(precos) * 0.75)
        preco_base = precos[min(idx_75, len(precos) - 1)]
        
        # Mas não pode ser maior que o máximo
        preco_base = min(preco_base, dados_mercado.preco_maximo * 0.95)
        
        return max(preco_base, preco_minimo)
    
    def _estrategia_maximizar_volume(
        self,
        dados_mercado: DadosMercado,
        preco_minimo: float
    ) -> float:
        """Estratégia: Preço baixo para maximizar vendas"""
        # Preço base: percentil 25 (mais baixo que 75% dos concorrentes)
        precos = sorted([p.preco for p in dados_mercado.precos])
        idx_25 = int(len(precos) * 0.25)
        preco_base = precos[idx_25] if idx_25 > 0 else precos[0]
        
        # Mas acima do mínimo do mercado (não precifica)
        preco_base = max(preco_base, dados_mercado.preco_minimo * 1.05)
        
        return max(preco_base, preco_minimo)
    
    def _estrategia_preco_competitivo(
        self,
        dados_mercado: DadosMercado,
        margem_minima: float,
        preco_minimo: float
    ) -> float:
        """Estratégia: Preço ligeiramente abaixo da média"""
        preco_base = dados_mercado.preco_medio * 0.98  # 2% abaixo da média
        
        return max(preco_base, preco_minimo)
    
    def _estrategia_preco_medio(
        self,
        dados_mercado: DadosMercado,
        margem_minima: float,
        margem_ideal: float,
        preco_minimo: float
    ) -> float:
        """Estratégia equilibrada: média ponderada entre min, média e max"""
        # Peso: 20% no mínimo, 50% na média, 30% no máximo
        preco_base = (
            dados_mercado.preco_minimo * 0.20 +
            dados_mercado.preco_medio * 0.50 +
            dados_mercado.preco_maximo * 0.30
        )
        
        return max(preco_base, preco_minimo)
    
    def _estrategia_penetracao(
        self,
        dados_mercado: DadosMercado,
        preco_minimo: float
    ) -> float:
        """Estratégia: Preço agressivo para entrar no mercado"""
        # 5% acima do mínimo de mercado (agressivo mas não suicida)
        preco_base = dados_mercado.preco_minimo * 1.05
        
        return max(preco_base, preco_minimo)
    
    def _estrategia_skimming(
        self,
        dados_mercado: DadosMercado,
        margem_ideal: float
    ) -> float:
        """Estratégia: Preço premium (próximo ao máximo)"""
        # 5% abaixo do máximo
        preco_base = dados_mercado.preco_maximo * 0.95
        
        return preco_base
    
    def _calcular_confianca(
        self,
        dados_mercado: DadosMercado,
        estrategia: EstrategiaPreco,
        margem_obtida: float,
        margem_minima: float
    ) -> float:
        """Calcula nível de confiança na sugestão (0-100)"""
        confianca = 50.0  # Base
        
        # Mais dados = mais confiança
        if dados_mercado.numero_concorrentes >= 10:
            confianca += 20
        elif dados_mercado.numero_concorrentes >= 5:
            confianca += 10
        elif dados_mercado.numero_concorrentes < 3:
            confianca -= 15
        
        # Margem boa = mais confiança
        if margem_obtida >= margem_minima * 1.5:
            confianca += 15
        elif margem_obtida >= margem_minima:
            confianca += 5
        else:
            confianca -= 20
        
        # Estratégias mais conservadoras = mais confiança
        if estrategia in [EstrategiaPreco.PRECO_MEDIO_MERCADO, EstrategiaPreco.PRECO_COMPETITIVO]:
            confianca += 10
        elif estrategia in [EstrategiaPreco.SKIMMING, EstrategiaPreco.PENETRACAO]:
            confianca -= 5
        
        return min(max(confianca, 0), 100)
    
    def _gerar_justificativa(
        self,
        estrategia: EstrategiaPreco,
        dados_mercado: DadosMercado,
        analise_posicao: Dict,
        margens: Dict
    ) -> str:
        """Gera texto explicativo da sugestão"""
        partes = []
        
        # Estratégia usada
        descricoes_estrategia = {
            EstrategiaPreco.MAXIMIZAR_MARGEM: "maximizar margem de lucro",
            EstrategiaPreco.MAXIMIZAR_VOLUME: "maximizar volume de vendas",
            EstrategiaPreco.PRECO_COMPETITIVO: "ser competitivo no mercado",
            EstrategiaPreco.PRECO_MEDIO_MERCADO: "equilibrar margem e competitividade",
            EstrategiaPreco.PENETRACAO: "penetrar agressivamente no mercado",
            EstrategiaPreco.SKIMMING: "posicionar como produto premium"
        }
        
        partes.append(
            f"Preço sugerido para {descricoes_estrategia.get(estrategia, 'posicionamento no mercado')}. "
        )
        
        # Dados de mercado
        partes.append(
            f"Mercado analisado: {dados_mercado.numero_concorrentes} concorrentes, "
            f"preços entre R${dados_mercado.preco_minimo:.2f} e R${dados_mercado.preco_maximo:.2f}, "
            f"média R${dados_mercado.preco_medio:.2f}. "
        )
        
        # Posição
        partes.append(
            f"Posicionamento sugerido: {analise_posicao['posicao'].replace('_', ' ').title()}, "
            f"percentil {analise_posicao['percentil']:.0f} do mercado. "
        )
        
        # Margem
        partes.append(
            f"Margem líquida estimada: {margens['margem_liquida_percentual']:.1f}%, "
            f"lucro unitário R${margens['lucro_unitario']:.2f}."
        )
        
        return "".join(partes)
    
    def comparar_estrategias(
        self,
        custo_produto: float,
        dados_mercado: DadosMercado,
        margem_minima: float = 0.15,
        custo_operacional: float = 0.0,
        marketplace: str = "mercado_livre"
    ) -> List[SugestaoPreco]:
        """
        Compara todas as estratégias disponíveis
        
        Returns:
            Lista de sugestões para cada estratégia
        """
        sugestoes = []
        
        for estrategia in EstrategiaPreco:
            sugestao = self.sugerir_preco(
                custo_produto=custo_produto,
                dados_mercado=dados_mercado,
                estrategia=estrategia,
                margem_minima_desejada=margem_minima,
                custo_operacional=custo_operacional,
                marketplace=marketplace
            )
            sugestoes.append(sugestao)
        
        # Ordena por margem líquida decrescente
        sugestoes.sort(key=lambda x: x.margem_liquida, reverse=True)
        
        return sugestoes


# Instância global
sugestor_preco = SugestorPreco()


def sugerir_preco_simples(
    custo: float,
    preco_mercado_min: float,
    preco_mercado_max: float,
    margem_desejada: float = 0.20
) -> float:
    """
    Função simplificada para sugestão rápida de preço
    
    Args:
        custo: Custo do produto
        preco_mercado_min: Menor preço de concorrente
        preco_mercado_max: Maior preço de concorrente
        margem_desejada: Margem desejada (0-1)
        
    Returns:
        Preço sugerido
    """
    preco_medio_mercado = (preco_mercado_min + preco_mercado_max) / 2
    
    # Preço base: média entre custo+margin e preço de mercado
    preco_custo_margin = custo / (1 - margem_desejada - 0.20)  # 20% para taxas
    
    preco_sugerido = (preco_custo_margin + preco_medio_mercado) / 2
    
    # Garante que está dentro do range de mercado
    preco_sugerido = max(preco_sugerido, preco_mercado_min * 1.05)
    preco_sugerido = min(preco_sugerido, preco_mercado_max * 0.95)
    
    return round(preco_sugerido, 2)
