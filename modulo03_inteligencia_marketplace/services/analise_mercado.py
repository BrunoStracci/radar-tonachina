"""
Análise de Mercado - Estatísticas e Tendências

Analisa dados de preços coletados para identificar tendências,
oportunidades e riscos de mercado.
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import mean, median, stdev
import json

from modulo03_inteligencia_marketplace.services.coletor_preco import (
    DadosMercado,
    PrecoConcorrente
)
from modulo03_inteligencia_marketplace.core.logger import get_logger

logger = get_logger(__name__)


@dataclass
class AnalisePreco:
    """Análise detalhada de preço para um produto"""
    preco_sugerido: float
    preco_minimo_recomendado: float
    preco_maximo_recomendado: float
    margem_esperada: float
    posicao_relativa: str  # "abaixo", "na_media", "acima", "premium"
    confianca: float  # 0-100
    fatores: List[str]
    riscos: List[str]
    oportunidades: List[str]


@dataclass
class TendenciaMercado:
    """Tendência de preço detectada"""
    direcao: str  # "alta", "baixa", "estavel"
    forca: float  # 0-100
    variacao_percentual: float
    periodo_dias: int
    confianca: float


class AnalisadorMercado:
    """
    Analisador de dados de mercado
    
    Fornece insights sobre:
    - Posição de preço relativa
    - Tendências de mercado
    - Oportunidades de pricing
    - Riscos de concorrência
    """
    
    def __init__(self):
        self.historico_precos: Dict[str, List[Tuple[datetime, DadosMercado]]] = {}
    
    def analisar_posicao_preco(
        self,
        meu_preco: float,
        dados_mercado: DadosMercado
    ) -> Dict[str, any]:
        """
        Analisa posição do preço em relação ao mercado
        
        Args:
            meu_preco: Meu preço atual
            dados_mercado: Dados de mercado coletados
            
        Returns:
            Dict com análise de posicionamento
        """
        if dados_mercado.numero_concorrentes == 0:
            return {
                "posicao": "sem_dados",
                "percentil": None,
                "diferenca_media": None
            }
        
        precos = [p.preco for p in dados_mercado.precos]
        preco_min = min(precos)
        preco_max = max(precos)
        
        # Calcula percentil
        abaixo = sum(1 for p in precos if p < meu_preco)
        percentil = (abaixo / len(precos)) * 100
        
        # Diferença da média
        diferenca_media = ((meu_preco - dados_mercado.preco_medio) / dados_mercado.preco_medio) * 100
        
        # Classifica posição
        if meu_preco <= preco_min * 1.05:  # Dentro de 5% do mínimo
            posicao = "muito_competitivo"
        elif percentil < 25:
            posicao = "abaixo_media"
        elif percentil < 50:
            posicao = "baixo_media"
        elif percentil < 75:
            posicao = "alto_media"
        elif meu_preco >= preco_max * 0.95:  # Dentro de 5% do máximo
            posicao = "premium"
        else:
            posicao = "acima_media"
        
        return {
            "posicao": posicao,
            "percentil": round(percentil, 1),
            "diferenca_media": round(diferenca_media, 1),
            "diferenca_minimo": round(((meu_preco - preco_min) / preco_min) * 100, 1),
            "diferenca_maximo": round(((meu_preco - preco_max) / preco_max) * 100, 1),
            "preco_minimo_mercado": preco_min,
            "preco_maximo_mercado": preco_max
        }
    
    def calcular_tendencia(
        self,
        produto_id: str,
        dias_historico: int = 7
    ) -> Optional[TendenciaMercado]:
        """
        Calcula tendência de preço baseado no histórico
        
        Args:
            produto_id: ID do produto
            dias_historico: Quantos dias analisar
            
        Returns:
            Tendência detectada ou None
        """
        if produto_id not in self.historico_precos:
            return None
        
        historico = self.historico_precos[produto_id]
        
        # Filtra dados recentes
        data_limite = datetime.now() - timedelta(days=dias_historico)
        dados_recentes = [(d, p) for d, p in historico if d >= data_limite]
        
        if len(dados_recentes) < 3:
            return None
        
        # Extrai preços médios
        precos = [p.preco_medio for _, p in dados_recentes]
        datas = [d for d, _ in dados_recentes]
        
        # Calcula variação
        variacao = ((precos[-1] - precos[0]) / precos[0]) * 100
        
        # Determina direção
        if abs(variacao) < 2:
            direcao = "estavel"
            forca = 100 - abs(variacao) * 10
        elif variacao > 0:
            direcao = "alta"
            forca = min(abs(variacao) * 5, 100)
        else:
            direcao = "baixa"
            forca = min(abs(variacao) * 5, 100)
        
        # Calcula confiança baseada na quantidade de dados
        confianca = min(len(dados_recentes) * 10, 100)
        
        return TendenciaMercado(
            direcao=direcao,
            forca=round(forca, 1),
            variacao_percentual=round(variacao, 2),
            periodo_dias=dias_historico,
            confianca=confianca
        )
    
    def identificar_anomalias(
        self,
        dados_mercado: DadosMercado
    ) -> List[Dict]:
        """
        Identifica anomalias nos preços do mercado
        
        Returns:
            Lista de anomalias detectadas
        """
        anomalias = []
        
        if dados_mercado.numero_concorrentes < 2:
            return anomalias
        
        precos = [p.preco for p in dados_mercado.precos]
        preco_medio = mean(precos)
        
        try:
            desvio_padrao = stdev(precos)
        except:
            desvio_padrao = 0
        
        # Identifica outliers (preços muito fora da média)
        for preco_item in dados_mercado.precos:
            diferenca = abs(preco_item.preco - preco_medio)
            
            # Se desvio > 2x o desvio padrão, é anomalia
            if desvio_padrao > 0 and diferenca > (2 * desvio_padrao):
                if preco_item.preco < preco_medio:
                    tipo = "preco_muito_baixo"
                    severidade = "alta" if diferenca > (3 * desvio_padrao) else "media"
                else:
                    tipo = "preco_muito_alto"
                    severidade = "media"
                
                anomalias.append({
                    "tipo": tipo,
                    "vendedor": preco_item.vendedor,
                    "preco": preco_item.preco,
                    "preco_medio": round(preco_medio, 2),
                    "desvio": round(diferenca, 2),
                    "severidade": severidade
                })
        
        # Verifica dispersão excessiva (guerra de preços)
        if dados_mercado.dispersao_preco > 30:
            anomalias.append({
                "tipo": "dispersao_alta",
                "dispersao_percentual": round(dados_mercado.dispersao_preco, 1),
                "interpretacao": "Mercado instável - possível guerra de preços"
            })
        
        return anomalias
    
    def analisar_concorrencia(
        self,
        dados_mercado: DadosMercado
    ) -> Dict[str, any]:
        """
        Analisa nível e tipo de concorrência
        """
        analise = {
            "nivel": "desconhecido",
            "numero_vendedores": dados_mercado.numero_concorrentes,
            "tem_loja_oficial": False,
            "concentracao": "dispersa",
            "risco": "baixo"
        }
        
        if dados_mercado.numero_concorrentes == 0:
            return analise
        
        # Verifica loja oficial
        for preco in dados_mercado.precos:
            if "Oficial" in preco.vendedor or "oficial" in preco.vendedor.lower():
                analise["tem_loja_oficial"] = True
                break
        
        # Nível de concorrência
        if dados_mercado.numero_concorrentes <= 2:
            analise["nivel"] = "baixo"
            analise["concentracao"] = "oligopolio"
        elif dados_mercado.numero_concorrentes <= 5:
            analise["nivel"] = "medio"
        elif dados_mercado.numero_concorrentes <= 10:
            analise["nivel"] = "alto"
            analise["risco"] = "medio"
        else:
            analise["nivel"] = "muito_alto"
            analise["risco"] = "alto"
        
        # Análise de preços das lojas oficiais
        if analise["tem_loja_oficial"]:
            precos_oficiais = [
                p.preco for p in dados_mercado.precos 
                if "Oficial" in p.vendedor
            ]
            if precos_oficiais:
                analise["preco_medio_oficial"] = round(mean(precos_oficiais), 2)
        
        return analise
    
    def calcular_elasticidade_preco(
        self,
        historico_precos: List[float],
        historico_vendas: List[int]
    ) -> Optional[float]:
        """
        Calcula elasticidade-preço da demanda
        
        E = (%ΔQ) / (%ΔP)
        
        Returns:
            Coeficiente de elasticidade ou None
        """
        if len(historico_precos) < 2 or len(historico_vendas) < 2:
            return None
        
        if len(historico_precos) != len(historico_vendas):
            return None
        
        try:
            # Calcula variações percentuais
            var_precos = [
                (historico_precos[i] - historico_precos[i-1]) / historico_precos[i-1]
                for i in range(1, len(historico_precos))
            ]
            
            var_vendas = [
                (historico_vendas[i] - historico_vendas[i-1]) / historico_vendas[i-1]
                if historico_vendas[i-1] > 0 else 0
                for i in range(1, len(historico_vendas))
            ]
            
            # Elasticidade média
            elasticidades = [
                var_vendas[i] / var_precos[i] 
                for i in range(len(var_precos))
                if var_precos[i] != 0
            ]
            
            if elasticidades:
                return round(mean(elasticidades), 2)
            
        except Exception as e:
            logger.warning(f"Erro ao calcular elasticidade: {e}")
        
        return None
    
    def gerar_insights(
        self,
        meu_preco: float,
        meu_custo: float,
        dados_mercado: DadosMercado
    ) -> Dict[str, List[str]]:
        """
        Gera insights acionáveis sobre o mercado
        
        Returns:
            Dict com oportunidades, riscos e recomendações
        """
        insights = {
            "oportunidades": [],
            "riscos": [],
            "recomendacoes": []
        }
        
        margem_atual = ((meu_preco - meu_custo) / meu_preco) * 100
        
        # Oportunidades
        if dados_mercado.preco_minimo > meu_preco * 1.1:  # 10% acima
            margem_potencial = ((dados_mercado.preco_minimo - meu_custo) / dados_mercado.preco_minimo) * 100
            insights["oportunidades"].append(
                f"Preço pode aumentar ~{round((dados_mercado.preco_minimo/meu_preco-1)*100, 0)}% "
                f"e ainda ser competitivo. Margem subiria de {round(margem_atual, 1)}% para {round(margem_potencial, 1)}%"
            )
        
        if dados_mercado.numero_concorrentes <= 2:
            insights["oportunidades"].append(
                "Pouca concorrência - oportunidade para preço premium"
            )
        
        if dados_mercado.dispersao_preco > 40:
            insights["oportunidades"].append(
                "Mercado disperso - possibilidade de diferenciação por preço"
            )
        
        # Riscos
        if meu_preco > dados_mercado.preco_medio * 1.2:
            insights["riscos"].append(
                f"Preço {round((meu_preco/dados_mercado.preco_medio-1)*100, 0)}% acima da média - risco de perder vendas"
            )
        
        if dados_mercado.numero_concorrentes > 15:
            insights["riscos"].append(
                "Alta concorrência - risco de guerra de preços"
            )
        
        # Verifica se tem loja oficial com preço baixo
        preco_oficial = None
        for p in dados_mercado.precos:
            if "Oficial" in p.vendedor:
                preco_oficial = p.preco
                break
        
        if preco_oficial and preco_oficial < meu_preco * 0.9:
            insights["riscos"].append(
                "Loja oficial com preço abaixo do seu - dificuldade para competir"
            )
        
        # Recomendações
        margem_minima_aceitavel = 15
        
        if margem_atual < margem_minima_aceitavel:
            insights["recomendacoes"].append(
                f"Margem atual ({round(margem_atual, 1)}%) abaixo do mínimo recomendado ({margem_minima_aceitavel}%). "
                "Considere aumentar preço ou buscar fornecedor alternativo."
            )
        
        # Recomendação de posicionamento
        if meu_preco < dados_mercado.preco_medio * 0.9:
            insights["recomendacoes"].append(
                "Preço muito abaixo do mercado. Aumente gradualmente para melhorar margem."
            )
        elif meu_preco > dados_mercado.preco_maximo:
            insights["recomendacoes"].append(
                "Preço acima do máximo de mercado. Reduza ou adicione valor diferenciado."
            )
        
        return insights


class RepositorioHistorico:
    """
    Armazena e recupera histórico de preços
    """
    
    def __init__(self, caminho_arquivo: str = "dados/historico_precos.json"):
        self.caminho = caminho_arquivo
        self._dados: Dict[str, List[Dict]] = {}
        self._carregar()
    
    def _carregar(self):
        """Carrega dados do arquivo"""
        import os
        if os.path.exists(self.caminho):
            try:
                with open(self.caminho, 'r') as f:
                    self._dados = json.load(f)
            except:
                self._dados = {}
    
    def _salvar(self):
        """Salva dados no arquivo"""
        import os
        os.makedirs(os.path.dirname(self.caminho), exist_ok=True)
        with open(self.caminho, 'w') as f:
            json.dump(self._dados, f, default=str, indent=2)
    
    def adicionar(
        self,
        produto_id: str,
        dados_mercado: DadosMercado
    ):
        """Adiciona entrada ao histórico"""
        if produto_id not in self._dados:
            self._dados[produto_id] = []
        
        entrada = {
            "data": datetime.now().isoformat(),
            "preco_medio": dados_mercado.preco_medio,
            "preco_minimo": dados_mercado.preco_minimo,
            "preco_maximo": dados_mercado.preco_maximo,
            "numero_concorrentes": dados_mercado.numero_concorrentes
        }
        
        self._dados[produto_id].append(entrada)
        
        # Mantém apenas últimos 90 dias
        self._limpar_antigos(produto_id, dias=90)
        
        self._salvar()
    
    def _limpar_antigos(self, produto_id: str, dias: int):
        """Remove entradas antigas"""
        if produto_id not in self._dados:
            return
        
        limite = datetime.now() - timedelta(days=dias)
        
        self._dados[produto_id] = [
            e for e in self._dados[produto_id]
            if datetime.fromisoformat(e["data"]) > limite
        ]
    
    def obter_historico(
        self,
        produto_id: str,
        dias: int = 30
    ) -> List[Dict]:
        """Obtém histórico recente"""
        if produto_id not in self._dados:
            return []
        
        limite = datetime.now() - timedelta(days=dias)
        
        return [
            e for e in self._dados[produto_id]
            if datetime.fromisoformat(e["data"]) > limite
        ]


# Instância global
analisador_mercado = AnalisadorMercado()
repositorio_historico = RepositorioHistorico()
