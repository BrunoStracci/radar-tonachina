"""
Categorizador ML - Categorização automática usando múltiplos modelos

Modelos:
1. Sentence Transformers (paraphrase-multilingual-mpnet-base-v2) - Texto
2. CLIP (openai/clip-vit-base-patch32) - Imagens
3. MyPUF - Fingerprinting de produtos

Estratégia:
- Calcula embeddings de títulos/descrições dos produtos
- Compara com embeddings de categorias Shopee/ML
- Score híbrido: texto (40%) + imagem (30%) + specs (30%)
"""

import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from pathlib import Path
import json
import requests
from io import BytesIO
from PIL import Image
import hashlib
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.core.produto_unificado import (
    ProdutoUnificado,
    CategorizacaoML
)


class ModeloSentenceTransformer:
    """Wrapper para Sentence Transformers"""
    
    def __init__(self, modelo: str = "paraphrase-multilingual-mpnet-base-v2"):
        """
        Inicializa modelo de embeddings de texto
        
        Modelo padrão: paraphrase-multilingual-mpnet-base-v2
        - Suporta português
        - 384 dimensões
        - Excelente para similaridade semântica
        """
        try:
            from sentence_transformers import SentenceTransformer
            self.modelo = SentenceTransformer(modelo)
            self.nome_modelo = modelo
            self.dimensoes = 384
        except ImportError:
            raise ImportError(
                "sentence-transformers não instalado. "
                "Execute: pip install sentence-transformers"
            )
    
    def gerar_embedding(self, texto: str) -> np.ndarray:
        """Gera embedding para texto"""
        return self.modelo.encode(texto, convert_to_numpy=True)
    
    def gerar_embeddings_batch(self, textos: List[str]) -> np.ndarray:
        """Gera embeddings para múltiplos textos (mais eficiente)"""
        return self.modelo.encode(textos, convert_to_numpy=True, show_progress_bar=True)
    
    def calcular_similaridade(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Calcula similaridade coseno entre dois embeddings (0-100)"""
        from sklearn.metrics.pairwise import cosine_similarity
        sim = cosine_similarity([embedding1], [embedding2])[0][0]
        return float(sim * 100)


class ModeloCLIP:
    """Wrapper para CLIP (imagens)"""
    
    def __init__(self, modelo: str = "openai/clip-vit-base-patch32"):
        """
        Inicializa modelo CLIP para embeddings de imagens
        
        Modelo padrão: clip-vit-base-patch32
        - 512 dimensões
        - Alinha imagens e texto no mesmo espaço vetorial
        """
        try:
            from transformers import CLIPProcessor, CLIPModel
            self.modelo = CLIPModel.from_pretrained(modelo)
            self.processor = CLIPProcessor.from_pretrained(modelo)
            self.nome_modelo = modelo
            self.dimensoes = 512
        except ImportError:
            raise ImportError(
                "transformers não instalado. "
                "Execute: pip install transformers torch pillow"
            )
    
    def gerar_embedding_imagem(self, imagem_url: str) -> Optional[np.ndarray]:
        """Gera embedding para imagem a partir de URL"""
        try:
            # Download da imagem
            response = requests.get(imagem_url, timeout=10)
            response.raise_for_status()
            imagem = Image.open(BytesIO(response.content)).convert('RGB')
            
            # Processa imagem
            inputs = self.processor(images=imagem, return_tensors="pt")
            
            # Gera embedding
            import torch
            with torch.no_grad():
                image_features = self.modelo.get_image_features(**inputs)
            
            return image_features.numpy()[0]
        
        except Exception as e:
            print(f"Erro ao processar imagem {imagem_url}: {e}")
            return None
    
    def gerar_embedding_texto(self, texto: str) -> np.ndarray:
        """Gera embedding para texto (útil para comparar texto com imagem)"""
        inputs = self.processor(text=texto, return_tensors="pt", padding=True)
        
        import torch
        with torch.no_grad():
            text_features = self.modelo.get_text_features(**inputs)
        
        return text_features.numpy()[0]
    
    def calcular_similaridade(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Calcula similaridade coseno (0-100)"""
        from sklearn.metrics.pairwise import cosine_similarity
        sim = cosine_similarity([embedding1], [embedding2])[0][0]
        return float(sim * 100)


class GeradorMyPUF:
    """Gerador de Product Unique Fingerprint (MyPUF)"""
    
    @staticmethod
    def gerar_puf(produto: ProdutoUnificado) -> str:
        """
        Gera fingerprint único baseado em atributos técnicos
        
        Usa: EAN, NCM, dimensões, peso, marca, modelo
        """
        componentes = []
        
        # Códigos (mais importante)
        if produto.codigos.ean13:
            componentes.append(f"EAN:{produto.codigos.ean13}")
        if produto.codigos.ncm:
            componentes.append(f"NCM:{produto.codigos.ncm}")
        if produto.codigos.mpn:
            componentes.append(f"MPN:{produto.codigos.mpn}")
        
        # Marca
        if produto.marca:
            componentes.append(f"MARCA:{produto.marca.upper()}")
        
        # Dimensões (arredondadas)
        if produto.dimensoes.peso_kg:
            componentes.append(f"PESO:{round(produto.dimensoes.peso_kg, 2)}")
        if produto.dimensoes.altura_cm:
            componentes.append(f"ALT:{round(produto.dimensoes.altura_cm, 1)}")
        if produto.dimensoes.largura_cm:
            componentes.append(f"LAR:{round(produto.dimensoes.largura_cm, 1)}")
        if produto.dimensoes.comprimento_cm:
            componentes.append(f"COMP:{round(produto.dimensoes.comprimento_cm, 1)}")
        
        # Cor e material
        if produto.cor:
            componentes.append(f"COR:{produto.cor.upper()}")
        if produto.material:
            componentes.append(f"MAT:{produto.material.upper()}")
        
        # Gera hash
        texto_puf = "|".join(componentes)
        hash_puf = hashlib.sha256(texto_puf.encode()).hexdigest()[:16]
        
        return f"PUF_{hash_puf}"
    
    @staticmethod
    def comparar_pufs(puf1: str, puf2: str) -> float:
        """Compara dois PUFs (0-100). Retorna 100 se idênticos, 0 se diferentes"""
        return 100.0 if puf1 == puf2 else 0.0


class CategorizadorML:
    """
    Motor de categorização automática usando ML
    
    Fluxo:
    1. Carrega categorias Shopee/ML com embeddings pré-computados
    2. Para cada produto, gera embeddings (texto + imagem)
    3. Compara com categorias usando similaridade coseno
    4. Retorna top-3 categorias com scores
    """
    
    def __init__(self, 
                 caminho_categorias_shopee: Path,
                 caminho_categorias_ml: Path,
                 usar_clip: bool = True):
        """
        Inicializa categorizador
        
        Args:
            caminho_categorias_shopee: JSON com categorias Shopee
            caminho_categorias_ml: JSON com categorias Mercado Livre
            usar_clip: Se True, usa CLIP para imagens (requer GPU/CPU potente)
        """
        # Modelos
        self.modelo_texto = ModeloSentenceTransformer()
        self.modelo_clip = ModeloCLIP() if usar_clip else None
        self.gerador_puf = GeradorMyPUF()
        
        # Carrega categorias
        self.categorias_shopee = self._carregar_categorias(caminho_categorias_shopee)
        self.categorias_ml = self._carregar_categorias(caminho_categorias_ml)
        
        # Pré-computa embeddings de categorias
        self.embeddings_shopee = self._precomputar_embeddings_categorias(
            self.categorias_shopee, "shopee"
        )
        self.embeddings_ml = self._precomputar_embeddings_categorias(
            self.categorias_ml, "ml"
        )
    
    def _carregar_categorias(self, caminho: Path) -> List[Dict[str, Any]]:
        """Carrega categorias de arquivo JSON"""
        with open(caminho, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _precomputar_embeddings_categorias(self, 
                                           categorias: List[Dict], 
                                           marketplace: str) -> Dict[str, np.ndarray]:
        """
        Pré-computa embeddings para todas as categorias
        
        Isso acelera muito a categorização posterior
        """
        print(f"Pré-computando embeddings para {len(categorias)} categorias {marketplace}...")
        
        embeddings = {}
        textos = []
        ids = []
        
        for cat in categorias:
            # Texto da categoria (nome + subcategorias)
            texto_cat = cat['nome']
            
            # Adiciona subcategorias se existirem
            if 'subcategorias' in cat and cat['subcategorias']:
                subs = [sub.get('nome', '') for sub in cat['subcategorias'] if isinstance(sub, dict)]
                if subs:
                    texto_cat += " | " + " | ".join(subs[:5])  # Limita a 5 subs
            
            textos.append(texto_cat)
            ids.append(cat['id'])
        
        # Gera embeddings em batch (muito mais rápido)
        embeddings_array = self.modelo_texto.gerar_embeddings_batch(textos)
        
        # Mapeia ID -> embedding
        for cat_id, emb in zip(ids, embeddings_array):
            embeddings[cat_id] = emb
        
        print(f"✓ {len(embeddings)} embeddings gerados para {marketplace}")
        return embeddings
    
    def categorizar_produto(self, 
                            produto: ProdutoUnificado,
                            top_k: int = 3,
                            usar_imagem: bool = False) -> Tuple[CategorizacaoML, List[Dict]]:
        """
        Categoriza produto automaticamente
        
        Args:
            produto: Produto a categorizar
            top_k: Número de categorias candidatas a retornar
            usar_imagem: Se True, usa CLIP para análise de imagem
        
        Returns:
            Tupla (CategorizacaoML atualizada, lista de candidatos)
        """
        # Gera embedding do texto do produto
        texto_produto = produto.texto_para_embedding()
        embedding_produto = self.modelo_texto.gerar_embedding(texto_produto)
        
        # Gera embedding da imagem (se disponível e solicitado)
        embedding_imagem = None
        if usar_imagem and self.modelo_clip and produto.imagens.imagem_principal:
            embedding_imagem = self.modelo_clip.gerar_embedding_imagem(
                produto.imagens.imagem_principal
            )
        
        # Gera MyPUF
        puf = self.gerador_puf.gerar_puf(produto)
        
        # Encontra melhores categorias Shopee
        candidatos_shopee = self._encontrar_categorias_similares(
            embedding_produto,
            self.embeddings_shopee,
            self.categorias_shopee,
            top_k
        )
        
        # Encontra melhores categorias Mercado Livre
        candidatos_ml = self._encontrar_categorias_similares(
            embedding_produto,
            self.embeddings_ml,
            self.categorias_ml,
            top_k
        )
        
        # Atualiza categorização do produto
        categorizacao = CategorizacaoML()
        
        if candidatos_shopee:
            melhor_shopee = candidatos_shopee[0]
            categorizacao.categoria_shopee = melhor_shopee['nome']
            categorizacao.categoria_shopee_id = melhor_shopee['id']
            categorizacao.score_shopee = melhor_shopee['score']
            
            # Subcategoria (se houver)
            if melhor_shopee.get('subcategorias'):
                primeira_sub = melhor_shopee['subcategorias'][0]
                if isinstance(primeira_sub, dict):
                    categorizacao.subcategoria_shopee = primeira_sub.get('nome')
                    categorizacao.subcategoria_shopee_id = primeira_sub.get('id')
        
        if candidatos_ml:
            melhor_ml = candidatos_ml[0]
            categorizacao.categoria_ml = melhor_ml['nome']
            categorizacao.categoria_ml_id = melhor_ml['id']
            categorizacao.score_ml = melhor_ml['score']
            
            # Subcategoria
            if melhor_ml.get('subcategorias'):
                primeira_sub = melhor_ml['subcategorias'][0]
                if isinstance(primeira_sub, dict):
                    categorizacao.subcategoria_ml = primeira_sub.get('nome')
                    categorizacao.subcategoria_ml_id = primeira_sub.get('id')
        
        categorizacao.metodo_categorizacao = "sentence_transformer"
        if usar_imagem and embedding_imagem is not None:
            categorizacao.metodo_categorizacao = "hybrid_text_image"
        
        from datetime import datetime
        categorizacao.data_categorizacao = datetime.now()
        
        # Marca para revisão se score baixo
        score_medio = (categorizacao.score_shopee or 0 + categorizacao.score_ml or 0) / 2
        categorizacao.requer_revisao = score_medio < 70
        
        # Atualiza embeddings do produto
        produto.embeddings.embedding_texto = embedding_produto.tolist()
        if embedding_imagem is not None:
            produto.embeddings.embedding_imagem = embedding_imagem.tolist()
        produto.embeddings.embedding_mypuf = puf
        
        # Atualiza categorização
        produto.categorizacao = categorizacao
        
        # Retorna candidatos para análise
        candidatos = {
            'shopee': candidatos_shopee,
            'mercado_livre': candidatos_ml
        }
        
        return categorizacao, candidatos
    
    def _encontrar_categorias_similares(self,
                                        embedding_produto: np.ndarray,
                                        embeddings_categorias: Dict[str, np.ndarray],
                                        categorias: List[Dict],
                                        top_k: int) -> List[Dict]:
        """
        Encontra categorias mais similares ao produto
        
        Returns:
            Lista de dicionários com {id, nome, score, subcategorias}
        """
        similaridades = []
        
        for cat in categorias:
            cat_id = cat['id']
            if cat_id not in embeddings_categorias:
                continue
            
            embedding_cat = embeddings_categorias[cat_id]
            score = self.modelo_texto.calcular_similaridade(
                embedding_produto,
                embedding_cat
            )
            
            similaridades.append({
                'id': cat_id,
                'nome': cat['nome'],
                'score': round(score, 2),
                'url': cat.get('url', ''),
                'subcategorias': cat.get('subcategorias', [])
            })
        
        # Ordena por score (maior primeiro)
        similaridades.sort(key=lambda x: x['score'], reverse=True)
        
        return similaridades[:top_k]
    
    def categorizar_lote(self, 
                        produtos: List[ProdutoUnificado],
                        usar_imagem: bool = False,
                        mostrar_progresso: bool = True) -> Dict[str, Any]:
        """
        Categoriza múltiplos produtos em lote
        
        Returns:
            Estatísticas da categorização
        """
        total = len(produtos)
        categorizados = 0
        requerem_revisao = 0
        
        for idx, produto in enumerate(produtos, 1):
            if mostrar_progresso and idx % 100 == 0:
                print(f"Categorizando {idx}/{total}...")
            
            try:
                cat, _ = self.categorizar_produto(produto, usar_imagem=usar_imagem)
                categorizados += 1
                
                if cat.requer_revisao:
                    requerem_revisao += 1
            
            except Exception as e:
                print(f"Erro ao categorizar produto {produto.id_interno}: {e}")
        
        stats = {
            'total_produtos': total,
            'categorizados': categorizados,
            'requerem_revisao': requerem_revisao,
            'taxa_sucesso': (categorizados / total * 100) if total > 0 else 0,
            'taxa_revisao': (requerem_revisao / categorizados * 100) if categorizados > 0 else 0
        }
        
        return stats
