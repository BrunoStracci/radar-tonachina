"""
Classificadores de Produtos
Classifica produtos em categorias estratégicas: Estrela, Base, Ruptura, Oceano Azul
"""

from datetime import datetime, timedelta
from typing import Optional, List
from .entidades import ProdutoMarketplace, Oportunidade


class ClassificadorProdutos:
    """
    Classifica produtos em categorias estratégicas baseado em métricas de performance
    
    Categorias:
    - Estrela: Alto giro, produto novo (30-60 dias)
    - Base: Vendas constantes, produto maduro (>120 dias)
    - Ruptura: Líder sem estoque (oportunidade imediata)
    - Oceano Azul: Baixa concorrência, alto potencial
    """
    
    def __init__(self):
        # Thresholds para classificação Estrela
        self.estrela_dias_min = 30
        self.estrela_dias_max = 60
        self.estrela_it_minimo = 5.0  # Índice de Tração mínimo
        
        # Thresholds para classificação Base
        self.base_dias_minimo = 120
        self.base_it_min = 2.0
        self.base_it_max = 5.0
        self.base_margem_minima = 0.15
        
        # Thresholds para Ruptura
        self.ruptura_vendas_minimas = 100
        
        # Thresholds para Oceano Azul
        self.oceano_azul_avaliacoes_max = 100
        self.oceano_azul_concorrentes_max = 3
    
    def calcular_indice_tracao(self, produto: ProdutoMarketplace) -> float:
        """
        Calcula Índice de Tração (IT): vendas por dia desde criação
        
        IT = vendas_totais / dias_de_vida
        
        Args:
            produto: Produto do marketplace
        
        Returns:
            IT (vendas/dia). Retorna 0 se data de criação não disponível.
        """
        if not produto.data_criacao:
            return 0.0
        
        dias_vida = (datetime.now() - produto.data_criacao).days
        
        # Evita divisão por zero
        if dias_vida <= 0:
            dias_vida = 1
        
        it = produto.vendas_totais / dias_vida
        return it
    
    def calcular_review_velocity(self, produto: ProdutoMarketplace) -> Optional[float]:
        """
        Calcula velocidade de reviews (reviews por dia)
        
        Indica engajamento recente dos compradores
        """
        if not produto.data_criacao or produto.numero_avaliacoes == 0:
            return None
        
        dias_vida = (datetime.now() - produto.data_criacao).days
        if dias_vida <= 0:
            return None
        
        return produto.numero_avaliacoes / dias_vida
    
    def eh_produto_estrela(
        self, 
        produto: ProdutoMarketplace,
        indice_tracao: Optional[float] = None
    ) -> bool:
        """
        Verifica se produto é classificado como Estrela
        
        Critérios:
        - Idade entre 30-60 dias
        - IT > 5 vendas/dia
        - Review velocity alta (opcional)
        """
        if not produto.data_criacao:
            return False
        
        dias_vida = (datetime.now() - produto.data_criacao).days
        
        # Verifica idade
        if not (self.estrela_dias_min <= dias_vida <= self.estrela_dias_max):
            return False
        
        # Calcula IT se não fornecido
        if indice_tracao is None:
            indice_tracao = self.calcular_indice_tracao(produto)
        
        # Verifica IT
        if indice_tracao < self.estrela_it_minimo:
            return False
        
        return True
    
    def eh_produto_base(
        self,
        produto: ProdutoMarketplace,
        margem_liquida: float,
        indice_tracao: Optional[float] = None,
        numero_concorrentes: int = 0
    ) -> bool:
        """
        Verifica se produto é classificado como Base (Sustentação)
        
        Critérios:
        - Idade > 120 dias
        - IT entre 2-5 vendas/dia (vendas constantes)
        - Margem > 15%
        - Menos de 3 concorrentes diretos
        """
        if not produto.data_criacao:
            return False
        
        dias_vida = (datetime.now() - produto.data_criacao).days
        
        # Verifica idade
        if dias_vida < self.base_dias_minimo:
            return False
        
        # Calcula IT se não fornecido
        if indice_tracao is None:
            indice_tracao = self.calcular_indice_tracao(produto)
        
        # Verifica IT (vendas constantes, não explosivas)
        if not (self.base_it_min <= indice_tracao <= self.base_it_max):
            return False
        
        # Verifica margem
        if margem_liquida < self.base_margem_minima:
            return False
        
        # Verifica concorrência (opcional)
        if numero_concorrentes > 3:
            return False
        
        return True
    
    def eh_produto_ruptura(
        self,
        produto: ProdutoMarketplace,
        eh_lider_categoria: bool = False
    ) -> bool:
        """
        Verifica se produto é classificado como Ruptura
        
        Critérios:
        - Estoque zerado
        - Histórico de vendas alto (>100 vendas)
        - Idealmente líder da categoria
        """
        # Verifica estoque
        if produto.estoque_disponivel > 0:
            return False
        
        # Verifica histórico de vendas
        if produto.vendas_totais < self.ruptura_vendas_minimas:
            return False
        
        # Bônus se for líder
        if eh_lider_categoria:
            return True
        
        # Mesmo sem ser líder, se tem muitas vendas e está sem estoque
        if produto.vendas_totais > 500:
            return True
        
        return False
    
    def eh_produto_oceano_azul(
        self,
        produto: ProdutoMarketplace,
        numero_concorrentes: int,
        tem_trafego_confirmado: bool = False
    ) -> bool:
        """
        Verifica se produto é classificado como Oceano Azul
        
        Critérios:
        - Baixa concorrência (<3 vendedores)
        - Poucas avaliações nos top 10 (<100 total)
        - Tráfego confirmado (ex: Portal de Tendências ML)
        - Sem lojas oficiais dominando
        """
        # Verifica concorrência
        if numero_concorrentes > self.oceano_azul_concorrentes_max:
            return False
        
        # Verifica se não é loja oficial (geralmente dominam)
        if produto.eh_loja_oficial:
            return False
        
        # Verifica número de avaliações (indica maturidade do mercado)
        if produto.numero_avaliacoes > self.oceano_azul_avaliacoes_max:
            return False
        
        # Idealmente tem tráfego confirmado
        if tem_trafego_confirmado:
            return True
        
        # Ou tem visualizações mas poucas vendas (oportunidade não explorada)
        if produto.visualizacoes_30d and produto.visualizacoes_30d > 1000:
            taxa_conversao = produto.calcular_taxa_conversao()
            if taxa_conversao < 0.01:  # Menos de 1% de conversão
                return True
        
        return False
    
    def classificar_oportunidade(
        self,
        oportunidade: Oportunidade,
        numero_concorrentes: int = 0,
        eh_lider_categoria: bool = False,
        tem_trafego_confirmado: bool = False
    ) -> str:
        """
        Classifica uma oportunidade em uma das categorias estratégicas
        
        Args:
            oportunidade: Oportunidade a classificar
            numero_concorrentes: Número de concorrentes diretos
            eh_lider_categoria: Se é líder da categoria
            tem_trafego_confirmado: Se tem tráfego confirmado (ex: Portal Tendências)
        
        Returns:
            String com classificação: "Estrela", "Base", "Ruptura", "Oceano Azul", "Oportunidade"
        """
        produto_mp = oportunidade.produto_marketplace
        it = oportunidade.indice_tracao
        margem = oportunidade.margem_liquida
        
        # Prioridade 1: Ruptura (oportunidade imediata)
        if self.eh_produto_ruptura(produto_mp, eh_lider_categoria):
            return "Ruptura"
        
        # Prioridade 2: Estrela (alto crescimento)
        if self.eh_produto_estrela(produto_mp, it):
            return "Estrela"
        
        # Prioridade 3: Oceano Azul (baixa concorrência)
        if self.eh_produto_oceano_azul(produto_mp, numero_concorrentes, tem_trafego_confirmado):
            return "Oceano Azul"
        
        # Prioridade 4: Base (sustentação)
        if self.eh_produto_base(produto_mp, margem, it, numero_concorrentes):
            return "Base"
        
        # Não se encaixa em nenhuma categoria específica
        return "Oportunidade"
    
    def calcular_risco_vazamento(
        self,
        numero_concorrentes: int,
        volatilidade_preco: float = 0.0,
        velocidade_entrada_concorrentes: float = 0.0
    ) -> str:
        """
        Calcula risco de vazamento de margem (guerra de preços)
        
        Args:
            numero_concorrentes: Número de vendedores ativos
            volatilidade_preco: Desvio padrão do preço nos últimos 30 dias (%)
            velocidade_entrada_concorrentes: Novos vendedores por semana
        
        Returns:
            "BAIXO", "MÉDIO" ou "ALTO"
        """
        score_risco = 0
        
        # Fator 1: Número de concorrentes
        if numero_concorrentes > 10:
            score_risco += 3
        elif numero_concorrentes > 5:
            score_risco += 2
        elif numero_concorrentes > 2:
            score_risco += 1
        
        # Fator 2: Volatilidade de preço
        if volatilidade_preco > 0.15:  # >15% de variação
            score_risco += 3
        elif volatilidade_preco > 0.10:
            score_risco += 2
        elif volatilidade_preco > 0.05:
            score_risco += 1
        
        # Fator 3: Velocidade de entrada de concorrentes
        if velocidade_entrada_concorrentes > 2:  # >2 novos/semana
            score_risco += 2
        elif velocidade_entrada_concorrentes > 1:
            score_risco += 1
        
        # Classifica risco
        if score_risco >= 6:
            return "ALTO"
        elif score_risco >= 3:
            return "MÉDIO"
        else:
            return "BAIXO"
    
    def estimar_tempo_retorno(
        self,
        investimento: float,
        lucro_unitario: float,
        indice_tracao: float
    ) -> Optional[int]:
        """
        Estima tempo para retorno do investimento em dias
        
        Args:
            investimento: Valor investido em estoque
            lucro_unitario: Lucro por unidade vendida
            indice_tracao: Vendas por dia (IT)
        
        Returns:
            Dias para retorno ou None se não for possível calcular
        """
        if lucro_unitario <= 0 or indice_tracao <= 0:
            return None
        
        lucro_diario = lucro_unitario * indice_tracao
        dias_retorno = investimento / lucro_diario
        
        return int(dias_retorno) + 1
    
    def gerar_observacoes(
        self,
        oportunidade: Oportunidade,
        numero_concorrentes: int = 0
    ) -> List[str]:
        """
        Gera observações e alertas sobre a oportunidade
        
        Returns:
            Lista de strings com observações
        """
        observacoes = []
        produto_mp = oportunidade.produto_marketplace
        
        # Alerta: Margem baixa
        if oportunidade.margem_liquida < 0.15:
            observacoes.append(f"⚠️ Margem baixa ({oportunidade.margem_liquida*100:.1f}%) - risco de não cobrir imprevistos")
        
        # Alerta: Alta concorrência
        if numero_concorrentes > 10:
            observacoes.append(f"⚠️ Alta concorrência ({numero_concorrentes} vendedores) - risco de guerra de preços")
        
        # Alerta: Produto muito novo
        if produto_mp.data_criacao:
            dias_vida = (datetime.now() - produto_mp.data_criacao).days
            if dias_vida < 15:
                observacoes.append("⚠️ Produto muito novo (<15 dias) - dados de vendas podem ser instáveis")
        
        # Alerta: Poucas avaliações
        if produto_mp.numero_avaliacoes < 10 and produto_mp.vendas_totais > 50:
            observacoes.append("⚠️ Poucas avaliações vs vendas - possível problema de qualidade")
        
        # Alerta: Avaliação baixa
        if produto_mp.avaliacao_media and produto_mp.avaliacao_media < 4.0:
            observacoes.append(f"⚠️ Avaliação baixa ({produto_mp.avaliacao_media:.1f}★) - risco de devoluções")
        
        # Positivo: Loja oficial
        if produto_mp.eh_loja_oficial:
            observacoes.append("✅ Loja oficial - produto validado pela plataforma")
        
        # Positivo: Alta conversão
        taxa_conversao = produto_mp.calcular_taxa_conversao()
        if taxa_conversao > 0.05:  # >5%
            observacoes.append(f"✅ Alta taxa de conversão ({taxa_conversao*100:.1f}%) - produto bem aceito")
        
        # Positivo: Alto IT
        if oportunidade.indice_tracao > 10:
            observacoes.append(f"✅ Giro muito alto ({oportunidade.indice_tracao:.1f} vendas/dia)")
        
        return observacoes
