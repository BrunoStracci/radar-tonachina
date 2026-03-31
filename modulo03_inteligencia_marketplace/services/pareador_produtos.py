"""
Pareador de Produtos
Faz matching entre produtos do fornecedor e marketplace usando múltiplas estratégias
"""

from rapidfuzz import fuzz, process
from typing import List, Tuple, Optional, Dict
import re

from ..core.entidades import ProdutoFornecedor, ProdutoMarketplace, MatchCandidate


class PareadorProdutos:
    """
    Faz matching entre produtos do fornecedor e marketplace
    
    Estratégias de pareamento:
    1. EAN/MPN exato (score 100)
    2. Similaridade textual (RapidFuzz)
    3. DNA técnico (especificações)
    4. Visual (CLIP - futuro)
    """
    
    SCORE_MINIMO_MATCH = 70  # Score mínimo para considerar match válido
    SCORE_MINIMO_CONFIAVEL = 85  # Score para considerar match confiável
    
    def __init__(self, score_minimo: float = 70):
        """
        Inicializa pareador
        
        Args:
            score_minimo: Score mínimo para considerar match (0-100)
        """
        self.score_minimo = score_minimo
    
    def normalizar_texto(self, texto: str) -> str:
        """
        Normaliza texto para comparação
        
        - Remove acentos
        - Converte para minúsculas
        - Remove caracteres especiais
        - Remove espaços extras
        """
        if not texto:
            return ""
        
        # Remove acentos
        texto = texto.lower().strip()
        
        # Remove caracteres especiais mas mantém espaços
        texto = re.sub(r'[^\w\s]', ' ', texto)
        
        # Remove espaços extras
        texto = re.sub(r'\s+', ' ', texto).strip()
        
        return texto
    
    def extrair_palavras_chave(self, texto: str) -> set:
        """
        Extrai palavras-chave relevantes do texto
        
        Remove stopwords comuns em português
        """
        stopwords = {
            'de', 'da', 'do', 'para', 'com', 'sem', 'em', 'o', 'a', 'os', 'as',
            'um', 'uma', 'uns', 'umas', 'e', 'ou', 'kit', 'conjunto', 'peca', 'peça'
        }
        
        texto_norm = self.normalizar_texto(texto)
        palavras = texto_norm.split()
        
        # Filtra stopwords e palavras muito curtas
        palavras_chave = {p for p in palavras if len(p) > 2 and p not in stopwords}
        
        return palavras_chave
    
    def calcular_similaridade_textual(self, texto1: str, texto2: str) -> float:
        """
        Calcula similaridade entre dois textos usando múltiplas métricas
        
        Args:
            texto1: Primeiro texto (ex: título do fornecedor)
            texto2: Segundo texto (ex: título do marketplace)
        
        Returns:
            Score de similaridade (0-100)
        """
        if not texto1 or not texto2:
            return 0.0
        
        # Normaliza textos
        t1_norm = self.normalizar_texto(texto1)
        t2_norm = self.normalizar_texto(texto2)
        
        if not t1_norm or not t2_norm:
            return 0.0
        
        # Métrica 1: Ratio simples (Levenshtein)
        score_ratio = fuzz.ratio(t1_norm, t2_norm)
        
        # Métrica 2: Partial ratio (substring matching)
        score_partial = fuzz.partial_ratio(t1_norm, t2_norm)
        
        # Métrica 3: Token sort ratio (ignora ordem das palavras)
        score_token_sort = fuzz.token_sort_ratio(t1_norm, t2_norm)
        
        # Métrica 4: Token set ratio (ignora palavras duplicadas)
        score_token_set = fuzz.token_set_ratio(t1_norm, t2_norm)
        
        # Bônus: Palavras-chave em comum
        palavras1 = self.extrair_palavras_chave(texto1)
        palavras2 = self.extrair_palavras_chave(texto2)
        
        if palavras1 and palavras2:
            palavras_comum = palavras1.intersection(palavras2)
            percentual_comum = len(palavras_comum) / max(len(palavras1), len(palavras2))
            bonus_palavras = percentual_comum * 20  # Até 20 pontos de bônus
        else:
            bonus_palavras = 0
        
        # Média ponderada das métricas
        score_final = (
            score_ratio * 0.25 +
            score_partial * 0.25 +
            score_token_sort * 0.30 +
            score_token_set * 0.20 +
            bonus_palavras
        )
        
        # Garante que não ultrapassa 100
        return min(score_final, 100.0)
    
    def calcular_score_dna_tecnico(
        self,
        produto_fornecedor: ProdutoFornecedor,
        produto_marketplace: ProdutoMarketplace
    ) -> float:
        """
        Calcula score baseado em atributos técnicos (DNA do produto)
        
        Compara:
        - EAN
        - MPN
        - Marca
        - Dimensões
        - Peso
        
        Returns:
            Score 0-100
        """
        score = 0.0
        fatores = 0
        
        # EAN match (peso 40)
        if produto_fornecedor.ean and hasattr(produto_marketplace, 'ean'):
            fatores += 1
            if produto_fornecedor.ean == produto_marketplace.ean:
                score += 40
        
        # MPN match (peso 30)
        if produto_fornecedor.mpn and hasattr(produto_marketplace, 'mpn'):
            fatores += 1
            if produto_fornecedor.mpn == produto_marketplace.mpn:
                score += 30
        
        # Marca match (peso 15)
        if produto_fornecedor.marca and hasattr(produto_marketplace, 'marca'):
            fatores += 1
            if self.normalizar_texto(produto_fornecedor.marca) == self.normalizar_texto(produto_marketplace.marca):
                score += 15
        
        # Peso similar (peso 10) - tolerância de 10%
        if produto_fornecedor.peso_kg and hasattr(produto_marketplace, 'peso_kg'):
            fatores += 1
            peso_mp = produto_marketplace.peso_kg
            if peso_mp:
                diferenca = abs(produto_fornecedor.peso_kg - peso_mp) / produto_fornecedor.peso_kg
                if diferenca <= 0.10:  # Até 10% de diferença
                    score += 10 * (1 - diferenca / 0.10)
        
        # Dimensões similares (peso 5)
        if all([produto_fornecedor.altura_cm, produto_fornecedor.largura_cm, produto_fornecedor.profundidade_cm]):
            if all([hasattr(produto_marketplace, 'altura_cm'), 
                   hasattr(produto_marketplace, 'largura_cm'),
                   hasattr(produto_marketplace, 'profundidade_cm')]):
                fatores += 1
                # Compara volume (tolerância de 15%)
                vol_fornecedor = produto_fornecedor.altura_cm * produto_fornecedor.largura_cm * produto_fornecedor.profundidade_cm
                vol_mp = produto_marketplace.altura_cm * produto_marketplace.largura_cm * produto_marketplace.profundidade_cm
                if vol_mp and vol_fornecedor:
                    diferenca = abs(vol_fornecedor - vol_mp) / vol_fornecedor
                    if diferenca <= 0.15:
                        score += 5 * (1 - diferenca / 0.15)
        
        # Se não há fatores para comparar, retorna 0
        if fatores == 0:
            return 0.0
        
        # Normaliza score baseado no número de fatores disponíveis
        # (Se só temos 2 fatores de 5, o score máximo possível é menor)
        score_normalizado = (score / fatores) * (fatores / 5)
        
        return min(score_normalizado, 100.0)
    
    def criar_match_candidate(
        self,
        produto_fornecedor: ProdutoFornecedor,
        produto_marketplace: ProdutoMarketplace
    ) -> MatchCandidate:
        """
        Cria candidato a match com todos os scores calculados
        
        Args:
            produto_fornecedor: Produto do fornecedor
            produto_marketplace: Produto do marketplace
        
        Returns:
            MatchCandidate com scores calculados
        """
        # Calcula score textual
        score_textual = self.calcular_similaridade_textual(
            produto_fornecedor.titulo,
            produto_marketplace.titulo
        )
        
        # Calcula score DNA técnico
        score_dna = self.calcular_score_dna_tecnico(
            produto_fornecedor,
            produto_marketplace
        )
        
        # Cria candidato
        candidate = MatchCandidate(
            produto_fornecedor=produto_fornecedor,
            produto_marketplace=produto_marketplace,
            score_textual=score_textual,
            score_visual=None,  # Será calculado com CLIP futuramente
            score_dna_tecnico=score_dna if score_dna > 0 else None
        )
        
        # Calcula score final
        candidate.calcular_score_final()
        
        return candidate
    
    def encontrar_melhor_match(
        self,
        produto_fornecedor: ProdutoFornecedor,
        candidatos_marketplace: List[ProdutoMarketplace],
        retornar_top_n: int = 1
    ) -> List[MatchCandidate]:
        """
        Encontra os melhores matches entre candidatos
        
        Args:
            produto_fornecedor: Produto do fornecedor
            candidatos_marketplace: Lista de candidatos do marketplace
            retornar_top_n: Número de melhores matches a retornar
        
        Returns:
            Lista de MatchCandidate ordenados por score (melhor primeiro)
        """
        if not candidatos_marketplace:
            return []
        
        # Cria candidatos para todos
        matches = []
        for candidato_mp in candidatos_marketplace:
            match = self.criar_match_candidate(produto_fornecedor, candidato_mp)
            
            # Só adiciona se passar do score mínimo
            if match.score_final >= self.score_minimo:
                matches.append(match)
        
        # Ordena por score final (maior primeiro)
        matches.sort(key=lambda x: x.score_final, reverse=True)
        
        # Retorna top N
        return matches[:retornar_top_n]
    
    def parear_lote(
        self,
        produtos_fornecedor: List[ProdutoFornecedor],
        produtos_marketplace: List[ProdutoMarketplace],
        max_candidatos_por_produto: int = 3
    ) -> Dict[str, List[MatchCandidate]]:
        """
        Pareia múltiplos produtos de uma vez
        
        Args:
            produtos_fornecedor: Lista de produtos do fornecedor
            produtos_marketplace: Lista de produtos do marketplace
            max_candidatos_por_produto: Máximo de matches por produto
        
        Returns:
            Dict mapeando código do produto -> lista de matches
        """
        resultados = {}
        
        for prod_fornecedor in produtos_fornecedor:
            matches = self.encontrar_melhor_match(
                prod_fornecedor,
                produtos_marketplace,
                retornar_top_n=max_candidatos_por_produto
            )
            
            if matches:
                resultados[prod_fornecedor.codigo] = matches
        
        return resultados
    
    def eh_match_confiavel(self, match: MatchCandidate) -> bool:
        """
        Verifica se match é confiável o suficiente para ação automática
        
        Args:
            match: Candidato a match
        
        Returns:
            True se match é confiável
        """
        # Match perfeito por EAN/MPN
        if match.score_dna_tecnico and match.score_dna_tecnico >= 95:
            return True
        
        # Score final muito alto
        if match.score_final >= self.SCORE_MINIMO_CONFIAVEL:
            return True
        
        # Score textual + DNA técnico ambos altos
        if match.score_textual >= 80 and match.score_dna_tecnico and match.score_dna_tecnico >= 70:
            return True
        
        return False
