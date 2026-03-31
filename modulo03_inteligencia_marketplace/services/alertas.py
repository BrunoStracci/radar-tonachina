"""
Sistema de Alertas - Notificações de Oportunidades

Detecta e notifica sobre:
- Preços abaixo do mercado (oportunidade de aumento)
- Preços acima do mercado (risco de perder vendas)
- Margens negativas ou muito baixas
- Tendências de mercado favoráveis
- Concorrência agressiva
"""

from typing import List, Dict, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import json
from pathlib import Path

from modulo03_inteligencia_marketplace.services.coletor_preco import DadosMercado
from modulo03_inteligencia_marketplace.services.sugestor_preco import SugestaoPreco
from modulo03_inteligencia_marketplace.core.logger import get_logger

logger = get_logger(__name__)


class TipoAlerta(Enum):
    """Tipos de alertas disponíveis"""
    OPORTUNIDADE_PRECO = "oportunidade_preco"  # Preço pode aumentar
    RISCO_PRECO_ALTO = "risco_preco_alto"  # Preço muito acima do mercado
    MARGEM_NEGATIVA = "margem_negativa"  # Preço abaixo do custo
    MARGEM_BAIXA = "margem_baixa"  # Margem abaixo do mínimo
    TENDENCIA_ALTA = "tendencia_alta"  # Preços subindo
    TENDENCIA_BAIXA = "tendencia_baixa"  # Preços caindo
    CONCORRENCIA_AGRESSIVA = "concorrencia_agressiva"  # Guerra de preços
    ESTRELA_IDENTIFICADA = "estrela_identificada"  # Produto campeão
    RUPTURA_DETECTADA = "ruptura_detectada"  # Produto sem estoque


class PrioridadeAlerta(Enum):
    """Prioridades de alertas"""
    CRITICA = "critica"  # Ação imediata necessária
    ALTA = "alta"  # Ação recomendada em 24h
    MEDIA = "media"  # Ação recomendada em 72h
    BAIXA = "baixa"  # Informativo


@dataclass
class Alerta:
    """Representa um alerta gerado"""
    id: str
    tipo: TipoAlerta
    prioridade: PrioridadeAlerta
    titulo: str
    mensagem: str
    produto_id: str
    produto_titulo: str
    dados_relacionados: Dict
    data_criacao: datetime = field(default_factory=datetime.now)
    data_expiracao: Optional[datetime] = None
    lido: bool = False
    acao_tomada: Optional[str] = None
    
    def __post_init__(self):
        if self.data_expiracao is None:
            # Alertas expiram em 7 dias por padrão
            self.data_expiracao = self.data_criacao + timedelta(days=7)
    
    def to_dict(self) -> Dict:
        """Converte para dicionário"""
        return {
            "id": self.id,
            "tipo": self.tipo.value,
            "prioridade": self.prioridade.value,
            "titulo": self.titulo,
            "mensagem": self.mensagem,
            "produto_id": self.produto_id,
            "produto_titulo": self.produto_titulo,
            "dados_relacionados": self.dados_relacionados,
            "data_criacao": self.data_criacao.isoformat(),
            "data_expiracao": self.data_expiracao.isoformat() if self.data_expiracao else None,
            "lido": self.lido,
            "acao_tomada": self.acao_tomada
        }


class RegrasAlerta:
    """
    Define regras para geração de alertas
    """
    
    # Thresholds configuráveis
    MARGEM_MINIMA_ACEITAVEL = 15.0  # 15%
    MARGEM_IDEAL = 25.0  # 25%
    DIFERENCA_PRECO_ALERTA = 20.0  # 20% de diferença gera alerta
    TENDENCIA_MINIMA = 5.0  # 5% de variação
    
    @classmethod
    def verificar_oportunidade_preco(
        cls,
        meu_preco: float,
        preco_sugerido: float,
        margem_atual: float,
        margem_potencial: float
    ) -> Optional[Dict]:
        """
        Verifica se há oportunidade de aumentar preço
        """
        if preco_sugerido <= meu_preco:
            return None
        
        diferenca_percentual = ((preco_sugerido - meu_preco) / meu_preco) * 100
        
        if diferenca_percentual < 5:  # Menos de 5% não vale a pena
            return None
        
        ganho_margem = margem_potencial - margem_atual
        
        if ganho_margem < 3:  # Menos de 3% de ganho
            return None
        
        prioridade = PrioridadeAlerta.ALTA if ganho_margem > 10 else PrioridadeAlerta.MEDIA
        
        return {
            "tipo": TipoAlerta.OPORTUNIDADE_PRECO,
            "prioridade": prioridade,
            "titulo": f"Oportunidade: Preço pode aumentar {diferenca_percentual:.0f}%",
            "mensagem": (
                f"Seu preço atual é R${meu_preco:.2f}, mas o mercado suporta R${preco_sugerido:.2f}. "
                f"Isso aumentaria sua margem de {margem_atual:.1f}% para {margem_potencial:.1f}% "
                f"(ganho de R${preco_sugerido - meu_preco:.2f} por venda)."
            ),
            "dados": {
                "preco_atual": meu_preco,
                "preco_sugerido": preco_sugerido,
                "aumento_percentual": round(diferenca_percentual, 1),
                "margem_atual": margem_atual,
                "margem_potencial": margem_potencial,
                "ganho_adicional": round(preco_sugerido - meu_preco, 2)
            }
        }
    
    @classmethod
    def verificar_risco_preco_alto(
        cls,
        meu_preco: float,
        preco_medio_mercado: float,
        margem_atual: float
    ) -> Optional[Dict]:
        """
        Verifica se preço está muito acima do mercado
        """
        if meu_preco <= preco_medio_mercado:
            return None
        
        diferenca_percentual = ((meu_preco - preco_medio_mercado) / preco_medio_mercado) * 100
        
        if diferenca_percentual < cls.DIFERENCA_PRECO_ALERTA:
            return None
        
        prioridade = PrioridadeAlerta.ALTA if diferenca_percentual > 30 else PrioridadeAlerta.MEDIA
        
        return {
            "tipo": TipoAlerta.RISCO_PRECO_ALTO,
            "prioridade": prioridade,
            "titulo": f"Atenção: Preço {diferenca_percentual:.0f}% acima da média",
            "mensagem": (
                f"Seu preço (R${meu_preco:.2f}) está {diferenca_percentual:.0f}% acima da média do mercado "
                f"(R${preco_medio_mercado:.2f}). Risco de perder vendas para concorrentes. "
                f"Considere reduzir para R${preco_medio_mercado * 1.05:.2f}."
            ),
            "dados": {
                "preco_atual": meu_preco,
                "preco_medio_mercado": preco_medio_mercado,
                "diferenca_percentual": round(diferenca_percentual, 1),
                "preco_recomendado": round(preco_medio_mercado * 1.05, 2),
                "margem_atual": margem_atual
            }
        }
    
    @classmethod
    def verificar_margem(cls, meu_preco: float, custo: float) -> Optional[Dict]:
        """
        Verifica se margem está adequada
        """
        if meu_preco <= 0 or custo <= 0:
            return None
        
        margem = ((meu_preco - custo) / meu_preco) * 100
        
        if meu_preco < custo:
            return {
                "tipo": TipoAlerta.MARGEM_NEGATIVA,
                "prioridade": PrioridadeAlerta.CRITICA,
                "titulo": "🚨 PREJUÍZO: Preço abaixo do custo!",
                "mensagem": (
                    f"Você está vendendo com prejuízo! "
                    f"Preço R${meu_preco:.2f} é menor que o custo R${custo:.2f}. "
                    f"Aumente o preço IMEDIATAMENTE para no mínimo R${custo * 1.2:.2f}."
                ),
                "dados": {
                    "preco": meu_preco,
                    "custo": custo,
                    "prejuizo": round(custo - meu_preco, 2),
                    "preco_minimo": round(custo * 1.2, 2)
                }
            }
        
        if margem < cls.MARGEM_MINIMA_ACEITAVEL:
            return {
                "tipo": TipoAlerta.MARGEM_BAIXA,
                "prioridade": PrioridadeAlerta.ALTA,
                "titulo": f"Margem baixa: {margem:.1f}% (mínimo: {cls.MARGEM_MINIMA_ACEITAVEL:.0f}%)",
                "mensagem": (
                    f"Sua margem atual ({margem:.1f}%) está abaixo do mínimo recomendado "
                    f"({cls.MARGEM_MINIMA_ACEITAVEL:.0f}%). Para ter margem saudável, "
                    f"o preço deveria ser pelo menos R${custo / 0.55:.2f}."
                ),
                "dados": {
                    "margem_atual": round(margem, 1),
                    "margem_minima": cls.MARGEM_MINIMA_ACEITAVEL,
                    "preco_recomendado": round(custo / 0.55, 2)
                }
            }
        
        return None
    
    @classmethod
    def verificar_tendencia(
        cls,
        tendencia: Optional["TendenciaMercado"]
    ) -> Optional[Dict]:
        """
        Verifica se há tendência de mercado importante
        """
        if tendencia is None:
            return None
        
        if tendencia.forca < cls.TENDENCIA_MINIMA:
            return None
        
        if tendencia.direcao == "alta":
            return {
                "tipo": TipoAlerta.TENDENCIA_ALTA,
                "prioridade": PrioridadeAlerta.MEDIA,
                "titulo": f"📈 Tendência: Preços subindo {tendencia.variacao_percentual:.1f}%",
                "mensagem": (
                    f"Os preços do mercado estão em alta ({tendencia.variacao_percentual:.1f}% "
                    f"nos últimos {tendencia.periodo_dias} dias). "
                    f"Ótimo momento para aumentar seu preço também!"
                ),
                "dados": {
                    "variacao_percentual": tendencia.variacao_percentual,
                    "periodo_dias": tendencia.periodo_dias,
                    "forca": tendencia.forca
                }
            }
        
        elif tendencia.direcao == "baixa":
            return {
                "tipo": TipoAlerta.TENDENCIA_BAIXA,
                "prioridade": PrioridadeAlerta.ALTA,
                "titulo": f"📉 Alerta: Preços caindo {abs(tendencia.variacao_percentual):.1f}%",
                "mensagem": (
                    f"Os preços do mercado estão em queda ({abs(tendencia.variacao_percentual):.1f}% "
                    f"nos últimos {tendencia.periodo_dias} dias). "
                    f"Avalie se precisa ajustar seu preço para manter competitividade."
                ),
                "dados": {
                    "variacao_percentual": tendencia.variacao_percentual,
                    "periodo_dias": tendencia.periodo_dias,
                    "forca": tendencia.forca
                }
            }
        
        return None


class GerenciadorAlertas:
    """
    Gerencia criação, armazenamento e notificação de alertas
    """
    
    def __init__(self, arquivo_persistencia: str = "dados/alertas.json"):
        self.arquivo = Path(arquivo_persistencia)
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        self._alertas: List[Alerta] = []
        self._callbacks: List[Callable] = []
        self._carregar()
    
    def _carregar(self):
        """Carrega alertas do arquivo"""
        if self.arquivo.exists():
            try:
                with open(self.arquivo, 'r') as f:
                    dados = json.load(f)
                    self._alertas = [self._dict_para_alerta(a) for a in dados]
            except Exception as e:
                logger.error(f"Erro ao carregar alertas: {e}")
                self._alertas = []
    
    def _salvar(self):
        """Salva alertas no arquivo"""
        try:
            with open(self.arquivo, 'w') as f:
                json.dump([a.to_dict() for a in self._alertas], f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Erro ao salvar alertas: {e}")
    
    def _dict_para_alerta(self, dados: Dict) -> Alerta:
        """Converte dicionário para Alerta"""
        return Alerta(
            id=dados["id"],
           tipo=TipoAlerta(dados["tipo"]),
            prioridade=PrioridadeAlerta(dados["prioridade"]),
            titulo=dados["titulo"],
            mensagem=dados["mensagem"],
            produto_id=dados["produto_id"],
            produto_titulo=dados["produto_titulo"],
            dados_relacionados=dados["dados_relacionados"],
            data_criacao=datetime.fromisoformat(dados["data_criacao"]),
            data_expiracao=datetime.fromisoformat(dados["data_expiracao"]) if dados["data_expiracao"] else None,
            lido=dados.get("lido", False),
            acao_tomada=dados.get("acao_tomada")
        )
    
    def _gerar_id(self) -> str:
        """Gera ID único para alerta"""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def criar_alerta(self, dados: Dict, produto_id: str, produto_titulo: str) -> Alerta:
        """Cria e armazena novo alerta"""
        alerta = Alerta(
            id=self._gerar_id(),
            tipo=dados["tipo"],
            prioridade=dados["prioridade"],
            titulo=dados["titulo"],
            mensagem=dados["mensagem"],
            produto_id=produto_id,
            produto_titulo=produto_titulo,
            dados_relacionados=dados["dados"]
        )
        
        self._alertas.append(alerta)
        self._salvar()
        
        # Notifica callbacks
        for callback in self._callbacks:
            try:
                callback(alerta)
            except Exception as e:
                logger.error(f"Erro em callback de alerta: {e}")
        
        logger.info(f"Alerta criado: {alerta.titulo}")
        
        return alerta
    
    def registrar_callback(self, callback: Callable):
        """Registra função para ser chamada quando alerta é criado"""
        self._callbacks.append(callback)
    
    def listar_alertas(
        self,
        lido: Optional[bool] = None,
        prioridade: Optional[PrioridadeAlerta] = None,
        tipo: Optional[TipoAlerta] = None,
        produto_id: Optional[str] = None
    ) -> List[Alerta]:
        """
        Lista alertas com filtros opcionais
        """
        alertas = self._alertas
        
        # Remove expirados
        agora = datetime.now()
        alertas = [a for a in alertas if a.data_expiracao is None or a.data_expiracao > agora]
        
        if lido is not None:
            alertas = [a for a in alertas if a.lido == lido]
        
        if prioridade is not None:
            alertas = [a for a in alertas if a.prioridade == prioridade]
        
        if tipo is not None:
            alertas = [a for a in alertas if a.tipo == tipo]
        
        if produto_id is not None:
            alertas = [a for a in alertas if a.produto_id == produto_id]
        
        # Ordena por prioridade e data
        prioridade_ordem = {
            PrioridadeAlerta.CRITICA: 0,
            PrioridadeAlerta.ALTA: 1,
            PrioridadeAlerta.MEDIA: 2,
            PrioridadeAlerta.BAIXA: 3
        }
        
        alertas.sort(key=lambda a: (prioridade_ordem[a.prioridade], a.data_criacao), reverse=False)
        
        return alertas
    
    def marcar_lido(self, alerta_id: str, lido: bool = True):
        """Marca alerta como lido/não lido"""
        for alerta in self._alertas:
            if alerta.id == alerta_id:
                alerta.lido = lido
                self._salvar()
                break
    
    def registrar_acao(self, alerta_id: str, acao: str):
        """Registra ação tomada para alerta"""
        for alerta in self._alertas:
            if alerta.id == alerta_id:
                alerta.acao_tomada = acao
                alerta.lido = True
                self._salvar()
                break
    
    def limpar_antigos(self, dias: int = 30):
        """Remove alertas mais antigos que X dias"""
        limite = datetime.now() - timedelta(days=dias)
        self._alertas = [a for a in self._alertas if a.data_criacao > limite]
        self._salvar()
    
    def estatisticas(self) -> Dict:
        """Retorna estatísticas dos alertas"""
        total = len(self._alertas)
        nao_lidos = len([a for a in self._alertas if not a.lido])
        
        por_prioridade = {
            "critica": len([a for a in self._alertas if a.prioridade == PrioridadeAlerta.CRITICA]),
            "alta": len([a for a in self._alertas if a.prioridade == PrioridadeAlerta.ALTA]),
            "media": len([a for a in self._alertas if a.prioridade == PrioridadeAlerta.MEDIA]),
            "baixa": len([a for a in self._alertas if a.prioridade == PrioridadeAlerta.BAIXA])
        }
        
        return {
            "total": total,
            "nao_lidos": nao_lidos,
            "por_prioridade": por_prioridade
        }


class VerificadorAutomatico:
    """
    Verifica automaticamente produtos e gera alertas
    """
    
    def __init__(self, gerenciador: GerenciadorAlertas):
        self.gerenciador = gerenciador
        self.regras = RegrasAlerta()
    
    def verificar_produto(
        self,
        produto_id: str,
        produto_titulo: str,
        meu_preco: float,
        custo: float,
        dados_mercado: DadosMercado,
        sugestao: SugestaoPreco,
        tendencia: Optional["TendenciaMercado"] = None
    ) -> List[Alerta]:
        """
        Verifica um produto e gera alertas relevantes
        
        Returns:
            Lista de alertas gerados
        """
        alertas_gerados = []
        
        # Verifica margem
        dados_alerta = self.regras.verificar_margem(meu_preco, custo)
        if dados_alerta:
            alerta = self.gerenciador.criar_alerta(dados_alerta, produto_id, produto_titulo)
            alertas_gerados.append(alerta)
        
        # Verifica oportunidade de preço
        margem_atual = ((meu_preco - custo) / meu_preco) * 100
        dados_alerta = self.regras.verificar_oportunidade_preco(
            meu_preco,
            sugestao.preco_sugerido,
            margem_atual,
            sugestao.margem_liquida
        )
        if dados_alerta:
            # Evita duplicar alerta se já tem margem negativa
            if not any(a.tipo == TipoAlerta.MARGEM_NEGATIVA for a in alertas_gerados):
                alerta = self.gerenciador.criar_alerta(dados_alerta, produto_id, produto_titulo)
                alertas_gerados.append(alerta)
        
        # Verifica risco de preço alto
        dados_alerta = self.regras.verificar_risco_preco_alto(
            meu_preco,
            dados_mercado.preco_medio,
            margem_atual
        )
        if dados_alerta:
            alerta = self.gerenciador.criar_alerta(dados_alerta, produto_id, produto_titulo)
            alertas_gerados.append(alerta)
        
        # Verifica tendência
        dados_alerta = self.regras.verificar_tendencia(tendencia)
        if dados_alerta:
            alerta = self.gerenciador.criar_alerta(dados_alerta, produto_id, produto_titulo)
            alertas_gerados.append(alerta)
        
        return alertas_gerados


# Instâncias globais
gerenciador_alertas = GerenciadorAlertas()
verificador = VerificadorAutomatico(gerenciador_alertas)


def criar_alerta_manual(
    tipo: TipoAlerta,
    prioridade: PrioridadeAlerta,
    titulo: str,
    mensagem: str,
    produto_id: str,
    produto_titulo: str,
    dados: Dict
) -> Alerta:
    """Cria alerta manualmente"""
    return gerenciador_alertas.criar_alerta({
        "tipo": tipo,
        "prioridade": prioridade,
        "titulo": titulo,
        "mensagem": mensagem,
        "dados": dados
    }, produto_id, produto_titulo)
