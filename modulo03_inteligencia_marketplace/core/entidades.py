"""
Entidades de Domínio
Define as estruturas de dados principais do sistema
"""

from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


@dataclass
class ProdutoFornecedor:
    """
    Produto extraído do fornecedor (Clink/Zeinimport)
    
    Representa um produto disponível para compra no fornecedor,
    com todos os dados necessários para análise de arbitragem.
    """
    codigo: str
    titulo: str
    preco_custo: float
    ean: Optional[str] = None
    mpn: Optional[str] = None  # Manufacturer Part Number
    marca: Optional[str] = None
    peso_kg: Optional[float] = None
    largura_cm: Optional[float] = None
    altura_cm: Optional[float] = None
    profundidade_cm: Optional[float] = None
    url_imagem: Optional[str] = None
    descricao: Optional[str] = None
    categoria: Optional[str] = None
    fornecedor: str = ""
    estoque_disponivel: int = 0
    quantidade_minima: int = 1
    data_atualizacao: Optional[datetime] = None
    
    def __post_init__(self):
        """Validações básicas após inicialização"""
        if self.preco_custo < 0:
            raise ValueError(f"Preço de custo não pode ser negativo: {self.preco_custo}")
        if self.peso_kg and self.peso_kg < 0:
            raise ValueError(f"Peso não pode ser negativo: {self.peso_kg}")


@dataclass
class ProdutoMarketplace:
    """
    Produto extraído do marketplace (Shopee/Mercado Livre)
    
    Representa um produto já anunciado no marketplace,
    com métricas de performance e vendas.
    """
    item_id: str
    titulo: str
    preco_venda: float
    vendas_totais: int
    estoque_disponivel: int
    visualizacoes_7d: Optional[int] = None
    visualizacoes_30d: Optional[int] = None
    avaliacao_media: Optional[float] = None  # 0-5 estrelas
    numero_avaliacoes: int = 0
    data_criacao: Optional[datetime] = None
    url: str = ""
    url_imagem: Optional[str] = None
    marketplace: str = "shopee"
    categoria: Optional[str] = None
    vendedor_id: Optional[str] = None
    vendedor_nome: Optional[str] = None
    eh_loja_oficial: bool = False
    
    def calcular_taxa_conversao(self) -> float:
        """Calcula taxa de conversão (vendas / visualizações)"""
        if self.visualizacoes_30d and self.visualizacoes_30d > 0:
            return self.vendas_totais / self.visualizacoes_30d
        return 0.0
    
    def __post_init__(self):
        """Validações básicas"""
        if self.preco_venda < 0:
            raise ValueError(f"Preço de venda não pode ser negativo: {self.preco_venda}")
        if self.vendas_totais < 0:
            raise ValueError(f"Vendas totais não podem ser negativas: {self.vendas_totais}")


@dataclass
class MatchCandidate:
    """
    Candidato a pareamento entre fornecedor e marketplace
    
    Representa uma possível correspondência entre um produto
    do fornecedor e um produto do marketplace.
    """
    produto_fornecedor: ProdutoFornecedor
    produto_marketplace: ProdutoMarketplace
    score_textual: float  # 0-100
    score_visual: Optional[float] = None  # 0-100 (CLIP)
    score_dna_tecnico: Optional[float] = None  # 0-100 (MPN, EAN, specs)
    score_final: float = 0.0
    
    def calcular_score_final(self, peso_textual=0.4, peso_visual=0.25, peso_dna=0.35):
        """
        Calcula score final ponderado
        
        Pesos padrão:
        - Textual: 40% (similaridade de título/descrição)
        - Visual: 25% (CLIP - similaridade de imagem)
        - DNA Técnico: 35% (MPN, EAN, especificações)
        """
        scores = []
        pesos = []
        
        if self.score_textual is not None:
            scores.append(self.score_textual)
            pesos.append(peso_textual)
        
        if self.score_visual is not None:
            scores.append(self.score_visual)
            pesos.append(peso_visual)
        
        if self.score_dna_tecnico is not None:
            scores.append(self.score_dna_tecnico)
            pesos.append(peso_dna)
        
        if not scores:
            self.score_final = 0.0
            return self.score_final
        
        # Normaliza pesos para somar 1.0
        soma_pesos = sum(pesos)
        pesos_normalizados = [p / soma_pesos for p in pesos]
        
        # Calcula média ponderada
        self.score_final = sum(s * p for s, p in zip(scores, pesos_normalizados))
        return self.score_final


@dataclass
class Oportunidade:
    """
    Oportunidade de arbitragem validada
    
    Representa um produto que passou por todas as validações
    e foi identificado como oportunidade de lucro.
    """
    produto_fornecedor: ProdutoFornecedor
    produto_marketplace: ProdutoMarketplace
    margem_bruta: float  # Decimal (ex: 0.25 = 25%)
    margem_liquida: float  # Decimal após taxas
    score_confianca: float  # 0-100 (do pareamento)
    classificacao: str  # "Estrela", "Base", "Ruptura", "Oceano Azul"
    indice_tracao: float  # Vendas por dia
    preco_sugerido: float  # Preço otimizado para anunciar
    roi_estimado: float  # Retorno sobre investimento
    tempo_retorno_dias: Optional[int] = None  # Estimativa de giro
    risco_vazamento: str = "BAIXO"  # BAIXO, MÉDIO, ALTO
    numero_concorrentes: int = 0
    data_analise: datetime = field(default_factory=datetime.now)
    observacoes: List[str] = field(default_factory=list)
    
    def adicionar_observacao(self, obs: str):
        """Adiciona observação sobre a oportunidade"""
        self.observacoes.append(obs)
    
    def eh_viavel(self, margem_minima: float = 0.12) -> bool:
        """Verifica se oportunidade é viável dado margem mínima"""
        return self.margem_liquida >= margem_minima
    
    def calcular_lucro_unitario(self) -> float:
        """Calcula lucro líquido unitário (base 1 unidade para arbitragem)"""
        return self.preco_sugerido * self.margem_liquida
    
    def calcular_investimento_necessario(self, quantidade: int = 1) -> float:
        """Calcula investimento necessário para comprar estoque"""
        qtd_minima = max(quantidade, self.produto_fornecedor.quantidade_minima)
        return self.produto_fornecedor.preco_custo * qtd_minima


@dataclass
class RelatorioArbitragem:
    """
    Relatório consolidado de análise de arbitragem
    
    Agrupa múltiplas oportunidades e fornece estatísticas.
    """
    oportunidades: List[Oportunidade]
    data_geracao: datetime = field(default_factory=datetime.now)
    total_produtos_analisados: int = 0
    total_oportunidades_encontradas: int = 0
    margem_media: float = 0.0
    roi_medio: float = 0.0
    investimento_total_necessario: float = 0.0
    lucro_potencial_total: float = 0.0
    
    def calcular_estatisticas(self):
        """Calcula estatísticas do relatório"""
        if not self.oportunidades:
            return
        
        self.total_oportunidades_encontradas = len(self.oportunidades)
        self.margem_media = sum(op.margem_liquida for op in self.oportunidades) / len(self.oportunidades)
        self.roi_medio = sum(op.roi_estimado for op in self.oportunidades) / len(self.oportunidades)
        
        for op in self.oportunidades:
            self.investimento_total_necessario += op.calcular_investimento_necessario()
            self.lucro_potencial_total += op.calcular_lucro_unitario()
    
    def filtrar_por_classificacao(self, classificacao: str) -> List[Oportunidade]:
        """Retorna oportunidades de uma classificação específica"""
        return [op for op in self.oportunidades if op.classificacao == classificacao]
    
    def top_oportunidades(self, n: int = 10, criterio: str = "margem") -> List[Oportunidade]:
        """
        Retorna top N oportunidades
        
        Critérios: 'margem', 'roi', 'tracao', 'confianca'
        """
        if criterio == "margem":
            return sorted(self.oportunidades, key=lambda x: x.margem_liquida, reverse=True)[:n]
        elif criterio == "roi":
            return sorted(self.oportunidades, key=lambda x: x.roi_estimado, reverse=True)[:n]
        elif criterio == "tracao":
            return sorted(self.oportunidades, key=lambda x: x.indice_tracao, reverse=True)[:n]
        elif criterio == "confianca":
            return sorted(self.oportunidades, key=lambda x: x.score_confianca, reverse=True)[:n]
        else:
            return self.oportunidades[:n]
