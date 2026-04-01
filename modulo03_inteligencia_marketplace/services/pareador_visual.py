"""
Pareador Visual - Matching de produtos por imagem usando CLIP

Compara imagens de produtos do fornecedor com imagens de produtos do marketplace
usando embeddings visuais do CLIP.
"""

import numpy as np
from typing import List, Dict, Optional, Any
from pathlib import Path
import requests
from io import BytesIO
from PIL import Image
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.core.produto_unificado import ProdutoUnificado
from modulo03_inteligencia_marketplace.services.model_manager import model_manager
from modulo03_inteligencia_marketplace.core.logger import get_logger, PerformanceLogger
from modulo03_inteligencia_marketplace.core.exceptions import MLModelError

logger = get_logger(__name__)


class PareadorVisual:
    """
    Matching visual de produtos usando CLIP

    Compara embeddings de imagens para encontrar produtos similares visualmente.
    Útil quando:
    - Títulos são diferentes mas imagens são iguais
    - Produtos são visualmente similares (mesma categoria)
    - Queremos validar matching por texto com evidência visual
    """

    def __init__(self, timeout_download: int = 10):
        """
        Inicializa pareador visual

        Args:
            timeout_download: Timeout em segundos para download de imagens
        """
        self.timeout_download = timeout_download
        logger.info("PareadorVisual inicializado")

    def _obter_modelo_clip(self):
        """Obtém modelo CLIP via ModelManager (lazy loading)"""
        try:
            return model_manager.get_clip_model()
        except Exception as e:
            logger.error(f"Erro ao obter CLIP: {e}")
            raise MLModelError(f"CLIP não disponível: {e}")

    def _download_imagem(self, url: str) -> Optional[Image.Image]:
        """
        Download de imagem com timeout

        Args:
            url: URL da imagem

        Returns:
            Imagem PIL ou None se falhar
        """
        try:
            response = requests.get(url, timeout=self.timeout_download)
            response.raise_for_status()
            imagem = Image.open(BytesIO(response.content)).convert("RGB")
            return imagem
        except Exception as e:
            logger.warning(f"Erro ao baixar imagem {url}: {e}")
            return None

    def gerar_embedding_imagem(self, url_imagem: str) -> Optional[np.ndarray]:
        """
        Gera embedding visual para uma imagem

        Args:
            url_imagem: URL da imagem

        Returns:
            Embedding (512 dimensões) ou None
        """
        try:
            # Download
            imagem = self._download_imagem(url_imagem)
            if imagem is None:
                return None

            # Obtém modelo CLIP
            modelo, processor = self._obter_modelo_clip()

            # Processa
            inputs = processor(images=imagem, return_tensors="pt")

            # Gera embedding
            import torch

            with torch.no_grad():
                image_features = modelo.get_image_features(**inputs)

            # Normaliza
            embedding = image_features.numpy()[0]
            embedding = embedding / np.linalg.norm(embedding)

            return embedding

        except Exception as e:
            logger.error(f"Erro ao gerar embedding para {url_imagem}: {e}")
            return None

    def calcular_similaridade_visual(self, url_imagem1: str, url_imagem2: str) -> Optional[float]:
        """
        Calcula similaridade visual entre duas imagens

        Args:
            url_imagem1: URL da primeira imagem
            url_imagem2: URL da segunda imagem

        Returns:
            Similaridade 0-100 ou None se falhar
        """
        with PerformanceLogger(logger, "calcular_similaridade_visual"):
            # Gera embeddings
            emb1 = self.gerar_embedding_imagem(url_imagem1)
            emb2 = self.gerar_embedding_imagem(url_imagem2)

            if emb1 is None or emb2 is None:
                return None

            # Similaridade coseno
            similaridade = np.dot(emb1, emb2)
            similaridade_pct = float(similaridade * 100)

            logger.debug(
                f"Similaridade visual: {similaridade_pct:.1f}%",
                extra={"extra_data": {"url1": url_imagem1[:50], "url2": url_imagem2[:50]}},
            )

            return similaridade_pct

    def encontrar_matches_visuais(
        self,
        url_imagem_query: str,
        produtos_candidatos: List[ProdutoUnificado],
        threshold: float = 70.0,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Encontra produtos visualmente similares a uma imagem de query

        Args:
            url_imagem_query: URL da imagem de busca
            produtos_candidatos: Lista de produtos para comparar
            threshold: Score mínimo (0-100)
            top_k: Número máximo de resultados

        Returns:
            Lista de matches ordenados por score visual
        """
        with PerformanceLogger(
            logger, "encontrar_matches_visuais", n_produtos=len(produtos_candidatos)
        ):
            logger.info(f"Buscando matches visuais para {len(produtos_candidatos)} produtos")

            matches = []

            for produto in produtos_candidatos:
                if not produto.imagens.imagem_principal:
                    continue

                # Calcula similaridade
                score = self.calcular_similaridade_visual(
                    url_imagem_query, produto.imagens.imagem_principal
                )

                if score is None:
                    continue

                if score >= threshold:
                    matches.append(
                        {
                            "id_produto": produto.id_interno,
                            "titulo": produto.titulo,
                            "fornecedor": produto.fornecedor,
                            "score_visual": round(score, 2),
                            "url_imagem": produto.imagens.imagem_principal,
                            "preco_custo": produto.preco.preco_custo if produto.preco else None,
                            "categoria": (
                                produto.categorizacao.categoria_shopee
                                if produto.categorizacao
                                else None
                            ),
                        }
                    )

            # Ordena por score
            matches.sort(key=lambda x: x["score_visual"], reverse=True)

            # Limita resultados
            matches = matches[:top_k]

            logger.info(f"Encontrados {len(matches)} matches visuais acima de {threshold}%")

            return matches

    def comparar_produto_marketplace(
        self,
        url_imagem_marketplace: str,
        titulo_marketplace: str,
        produtos_fornecedor: List[ProdutoUnificado],
        peso_visual: float = 0.5,
        peso_texto: float = 0.5,
        threshold: float = 60.0,
    ) -> List[Dict[str, Any]]:
        """
        Compara produto do marketplace com fornecedores (texto + visual)

        Args:
            url_imagem_marketplace: URL da imagem do produto marketplace
            titulo_marketplace: Título do produto marketplace
            produtos_fornecedor: Produtos dos fornecedores
            peso_visual: Peso do score visual (0-1)
            peso_texto: Peso do score de texto (0-1)
            threshold: Score mínimo combinado

        Returns:
            Matches combinados ordenados por score híbrido
        """
        from modulo03_inteligencia_marketplace.services.model_manager import model_manager
        from sklearn.metrics.pairwise import cosine_similarity

        with PerformanceLogger(logger, "comparar_produto_marketplace"):
            logger.info(
                f"Comparando produto marketplace com {len(produtos_fornecedor)} fornecedores"
            )

            # Embedding do título do marketplace (texto)
            modelo_texto = model_manager.get_sentence_transformer()
            embedding_titulo_mp = modelo_texto.encode(titulo_marketplace, convert_to_numpy=True)

            # Embedding da imagem do marketplace (visual)
            embedding_imagem_mp = self.gerar_embedding_imagem(url_imagem_marketplace)

            matches = []

            for produto in produtos_fornecedor:
                scores = {}

                # Score de texto (se título disponível)
                if produto.titulo:
                    embedding_titulo_prod = modelo_texto.encode(
                        produto.titulo, convert_to_numpy=True
                    )
                    sim_texto = cosine_similarity([embedding_titulo_mp], [embedding_titulo_prod])[
                        0
                    ][0]
                    scores["texto"] = float(sim_texto * 100)

                # Score visual (se imagem disponível)
                if embedding_imagem_mp is not None and produto.imagens.imagem_principal:
                    emb_imagem_prod = self.gerar_embedding_imagem(produto.imagens.imagem_principal)
                    if emb_imagem_prod is not None:
                        sim_visual = np.dot(embedding_imagem_mp, emb_imagem_prod)
                        scores["visual"] = float(sim_visual * 100)

                # Score combinado
                if "texto" in scores and "visual" in scores:
                    score_combinado = scores["texto"] * peso_texto + scores["visual"] * peso_visual
                    metodo = "hybrid_text_image"
                elif "texto" in scores:
                    score_combinado = scores["texto"]
                    metodo = "text_only"
                elif "visual" in scores:
                    score_combinado = scores["visual"]
                    metodo = "visual_only"
                else:
                    continue

                if score_combinado >= threshold:
                    matches.append(
                        {
                            "id_produto": produto.id_interno,
                            "titulo": produto.titulo,
                            "fornecedor": produto.fornecedor,
                            "score_combinado": round(score_combinado, 2),
                            "score_texto": round(scores.get("texto", 0), 2),
                            "score_visual": round(scores.get("visual", 0), 2),
                            "metodo": metodo,
                            "url_imagem": produto.imagens.imagem_principal,
                            "preco_custo": produto.preco.preco_custo if produto.preco else None,
                            "margem_potencial": None,  # Calculado posteriormente
                        }
                    )

            # Ordena por score combinado
            matches.sort(key=lambda x: x["score_combinado"], reverse=True)

            logger.info(f"Encontrados {len(matches)} matches combinados")

            return matches

    def batch_processar_imagens(
        self, urls_imagens: List[str], batch_size: int = 8
    ) -> List[Optional[np.ndarray]]:
        """
        Processa múltiplas imagens em batch (mais eficiente)

        Args:
            urls_imagens: Lista de URLs
            batch_size: Tamanho do batch

        Returns:
            Lista de embeddings
        """
        embeddings = []

        for i in range(0, len(urls_imagens), batch_size):
            batch = urls_imagens[i : i + batch_size]

            # Downloads
            imagens = []
            for url in batch:
                img = self._download_imagem(url)
                imagens.append(img)

            # Filtra None
            imagens_validas = [img for img in imagens if img is not None]

            if not imagens_validas:
                embeddings.extend([None] * len(batch))
                continue

            # Processa batch
            try:
                modelo, processor = self._obter_modelo_clip()
                inputs = processor(images=imagens_validas, return_tensors="pt", padding=True)

                import torch

                with torch.no_grad():
                    features = modelo.get_image_features(**inputs)

                # Normaliza
                batch_embeddings = features.numpy()
                batch_embeddings = batch_embeddings / np.linalg.norm(
                    batch_embeddings, axis=1, keepdims=True
                )

                # Mapeia de volta (incluindo None para falhas)
                idx_valido = 0
                for img in imagens:
                    if img is not None:
                        embeddings.append(batch_embeddings[idx_valido])
                        idx_valido += 1
                    else:
                        embeddings.append(None)

            except Exception as e:
                logger.error(f"Erro no batch: {e}")
                embeddings.extend([None] * len(batch))

        return embeddings


# Instância global
pareador_visual = PareadorVisual()


def get_pareador_visual() -> PareadorVisual:
    """Retorna instância do pareador visual"""
    return pareador_visual
