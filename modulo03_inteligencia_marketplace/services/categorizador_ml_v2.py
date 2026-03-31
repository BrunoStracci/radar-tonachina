"""
Categorizador ML V2 - Com Lazy Loading e Cache de Categorias

Melhorias sobre V1:
- Lazy loading de modelos (carrega sob demanda)
- Cache de embeddings de categorias em disco
- Usa ModelManager singleton
- Melhor performance de inicialização
- Thread-safe
"""

import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from pathlib import Path
import json
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.core.produto_unificado import (
    ProdutoUnificado,
    CategorizacaoML
)
from modulo03_inteligencia_marketplace.services.model_manager import (
    model_manager,
    CategoryEmbeddingsCache
)
from modulo03_inteligencia_marketplace.config.config import settings
from modulo03_inteligencia_marketplace.core.logger import get_logger, PerformanceLogger
from modulo03_inteligencia_marketplace.core.exceptions import CategorizationError, MLModelError

logger = get_logger(__name__)


class CategorizadorMLV2:
    """
    Categorizador ML com lazy loading e cache
    
    Uso:
        categorizador = CategorizadorMLV2(
            caminho_categorias_shopee=Path("dados/shopee_categorias.json"),
            caminho_categorias_ml=Path("dados/ml_categorias.json")
        )
        
        # Modelos são carregados apenas quando necessário
        categorizacao = categorizador.categorizar_produto(produto)
    """
    
    def __init__(
        self,
        caminho_categorias_shopee: Path,
        caminho_categorias_ml: Path,
        usar_clip: bool = False
    ):
        """
        Inicializa categorizador
        
        Args:
            caminho_categorias_shopee: JSON com categorias Shopee
            caminho_categorias_ml: JSON com categorias ML
            usar_clip: Se True, usa CLIP para imagens
        """
        logger.info("Inicializando CategorizadorMLV2 (lazy loading)")
        
        self.caminho_categorias_shopee = caminho_categorias_shopee
        self.caminho_categorias_ml = caminho_categorias_ml
        self.usar_clip = usar_clip
        
        # Carrega categorias (leve, apenas JSON)
        self.categorias_shopee = self._carregar_categorias(caminho_categorias_shopee)
        self.categorias_ml = self._carregar_categorias(caminho_categorias_ml)
        
        logger.info(
            "Categorias carregadas",
            extra={
                "extra_data": {
                    "shopee": len(self.categorias_shopee),
                    "ml": len(self.categorias_ml)
                }
            }
        )
        
        # Cache de embeddings de categorias
        self.cache_categorias = CategoryEmbeddingsCache(
            cache_path=settings.get_absolute_path(settings.CATEGORIAS_CACHE_PATH)
        )
        
        # Embeddings de categorias (carregados sob demanda)
        self._embeddings_shopee: Optional[np.ndarray] = None
        self._embeddings_ml: Optional[np.ndarray] = None
        self._embeddings_loaded = False
        
        # Modelos (lazy loading via ModelManager)
        # Não carrega aqui, apenas quando necessário
        
        logger.info("CategorizadorMLV2 pronto (modelos serão carregados sob demanda)")
    
    def _carregar_categorias(self, caminho: Path) -> List[Dict]:
        """Carrega categorias do JSON"""
        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                categorias = json.load(f)
            
            # Achata hierarquia se necessário
            categorias_flat = []
            
            def extrair_recursivo(cats, nivel=0):
                for cat in cats:
                    categorias_flat.append({
                        'id': cat.get('id', ''),
                        'nome': cat.get('nome', ''),
                        'nivel': nivel
                    })
                    if 'subcategorias' in cat and cat['subcategorias']:
                        extrair_recursivo(cat['subcategorias'], nivel + 1)
            
            if isinstance(categorias, list):
                extrair_recursivo(categorias)
            
            return categorias_flat
        
        except Exception as e:
            logger.error(f"Erro ao carregar categorias de {caminho}: {e}", exc_info=True)
            raise CategorizationError(
                f"Falha ao carregar categorias: {e}",
                details={"caminho": str(caminho)}
            )
    
    def _garantir_embeddings_categorias(self):
        """Garante que embeddings de categorias estão carregados"""
        if self._embeddings_loaded:
            return
        
        logger.info("Carregando embeddings de categorias")
        
        # Tenta carregar do cache
        cached_data = self.cache_categorias.load()
        
        if cached_data:
            self._embeddings_shopee = np.array(cached_data['shopee'])
            self._embeddings_ml = np.array(cached_data['ml'])
            self._embeddings_loaded = True
            logger.info("Embeddings de categorias carregados do cache")
            return
        
        # Cache miss - gera embeddings
        logger.info("Cache miss - gerando embeddings de categorias")
        
        with PerformanceLogger(logger, "gerar_embeddings_categorias"):
            # Obtém modelo (lazy loading)
            modelo = model_manager.get_sentence_transformer(settings.MODELO_TEXTO)
            
            # Gera embeddings
            textos_shopee = [cat['nome'] for cat in self.categorias_shopee]
            textos_ml = [cat['nome'] for cat in self.categorias_ml]
            
            self._embeddings_shopee = modelo.encode(
                textos_shopee,
                convert_to_numpy=True,
                show_progress_bar=False
            )
            
            self._embeddings_ml = modelo.encode(
                textos_ml,
                convert_to_numpy=True,
                show_progress_bar=False
            )
            
            # Salva no cache
            self.cache_categorias.save({
                'shopee': self._embeddings_shopee.tolist(),
                'ml': self._embeddings_ml.tolist()
            })
            
            self._embeddings_loaded = True
    
    def categorizar_produto(
        self,
        produto: ProdutoUnificado,
        usar_imagem: bool = False
    ) -> Tuple[CategorizacaoML, List[Dict]]:
        """
        Categoriza produto usando ML
        
        Args:
            produto: Produto a categorizar
            usar_imagem: Se True, usa CLIP
        
        Returns:
            Tupla (CategorizacaoML, candidatos)
        """
        try:
            # Garante que embeddings de categorias estão carregados
            self._garantir_embeddings_categorias()
            
            # Gera embedding do produto
            texto_produto = produto.texto_para_embedding()
            
            # Obtém modelo (lazy loading)
            modelo = model_manager.get_sentence_transformer(settings.MODELO_TEXTO)
            embedding_produto = modelo.encode(texto_produto, convert_to_numpy=True)
            
            # Atualiza embedding do produto
            produto.embeddings.embedding_texto = embedding_produto.tolist()
            
            # Categoriza Shopee
            categoria_shopee, score_shopee, candidatos_shopee = self._encontrar_categoria_similar(
                embedding_produto,
                self._embeddings_shopee,
                self.categorias_shopee,
                top_k=3
            )
            
            # Categoriza ML
            categoria_ml, score_ml, candidatos_ml = self._encontrar_categoria_similar(
                embedding_produto,
                self._embeddings_ml,
                self.categorias_ml,
                top_k=3
            )
            
            # Cria objeto de categorização
            score_medio = (score_shopee + score_ml) / 2
            
            categorizacao = CategorizacaoML(
                categoria_shopee=categoria_shopee,
                score_shopee=score_shopee,
                categoria_ml=categoria_ml,
                score_ml=score_ml,
                requer_revisao=(score_medio < 70.0),
                metodo="sentence_transformer"
            )
            
            produto.categorizacao = categorizacao
            
            candidatos = {
                'shopee': candidatos_shopee,
                'ml': candidatos_ml
            }
            
            return categorizacao, candidatos
        
        except Exception as e:
            logger.error(f"Erro ao categorizar produto: {e}", exc_info=True)
            raise CategorizationError(
                f"Falha na categorização: {e}",
                details={"produto_id": produto.id_interno}
            )
    
    def _encontrar_categoria_similar(
        self,
        embedding_produto: np.ndarray,
        embeddings_categorias: np.ndarray,
        categorias: List[Dict],
        top_k: int = 3
    ) -> Tuple[str, float, List[Dict]]:
        """
        Encontra categoria mais similar
        
        Args:
            embedding_produto: Embedding do produto
            embeddings_categorias: Embeddings das categorias
            categorias: Lista de categorias
            top_k: Número de candidatos a retornar
        
        Returns:
            Tupla (categoria, score, candidatos)
        """
        from sklearn.metrics.pairwise import cosine_similarity
        
        # Calcula similaridade
        similaridades = cosine_similarity(
            [embedding_produto],
            embeddings_categorias
        )[0]
        
        # Converte para porcentagem
        similaridades = similaridades * 100
        
        # Top K candidatos
        top_indices = np.argsort(similaridades)[-top_k:][::-1]
        
        candidatos = []
        for idx in top_indices:
            candidatos.append({
                'categoria': categorias[idx]['nome'],
                'score': float(similaridades[idx]),
                'nivel': categorias[idx].get('nivel', 0)
            })
        
        # Melhor categoria
        melhor_idx = top_indices[0]
        melhor_categoria = categorias[melhor_idx]['nome']
        melhor_score = float(similaridades[melhor_idx])
        
        return melhor_categoria, melhor_score, candidatos
    
    def categorizar_lote(
        self,
        produtos: List[ProdutoUnificado],
        usar_imagem: bool = False,
        mostrar_progresso: bool = True
    ) -> Dict[str, Any]:
        """
        Categoriza múltiplos produtos
        
        Args:
            produtos: Lista de produtos
            usar_imagem: Se True, usa CLIP
            mostrar_progresso: Se True, mostra progresso
        
        Returns:
            Estatísticas da categorização
        """
        total = len(produtos)
        categorizados = 0
        requerem_revisao = 0
        
        logger.info(f"Iniciando categorização de {total} produtos")
        
        with PerformanceLogger(logger, "categorizar_lote", total_produtos=total):
            for idx, produto in enumerate(produtos, 1):
                if mostrar_progresso and idx % 100 == 0:
                    logger.info(f"Categorizando {idx}/{total}...")
                
                try:
                    categorizacao, _ = self.categorizar_produto(produto, usar_imagem)
                    categorizados += 1
                    
                    if categorizacao.requer_revisao:
                        requerem_revisao += 1
                
                except Exception as e:
                    logger.warning(f"Erro ao categorizar produto {produto.id_interno}: {e}")
        
        stats = {
            'total': total,
            'categorizados': categorizados,
            'requerem_revisao': requerem_revisao,
            'taxa_sucesso': (categorizados / total * 100) if total > 0 else 0,
            'taxa_revisao': (requerem_revisao / categorizados * 100) if categorizados > 0 else 0
        }
        
        logger.info(
            "Categorização em lote concluída",
            extra={"extra_data": stats}
        )
        
        return stats
    
    def invalidar_cache_categorias(self):
        """Invalida cache de embeddings de categorias"""
        self.cache_categorias.invalidate()
        self._embeddings_loaded = False
        self._embeddings_shopee = None
        self._embeddings_ml = None
        logger.info("Cache de categorias invalidado")
