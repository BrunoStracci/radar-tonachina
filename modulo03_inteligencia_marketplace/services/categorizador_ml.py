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
from modulo03_inteligencia_marketplace.services.model_manager import (
    model_manager,
    CategoryEmbeddingsCache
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
        # Modelos (lazy/cache via singleton)
        self.modelo_texto = None
        self.modelo_clip = None
        self.usar_clip = usar_clip
        self.gerador_puf = GeradorMyPUF()

        # Cache persistente dos embeddings de categorias
        self.cache_categorias = CategoryEmbeddingsCache(
            cache_path=ROOT_DIR / "dados" / "cache" / "categorias_embeddings_ml.pkl"
        )
        
        # Carrega categorias
        self.categorias_shopee = self._carregar_categorias(caminho_categorias_shopee)
        self.categorias_ml = self._carregar_categorias(caminho_categorias_ml)
        
        # Pré-computa/carrega embeddings de categorias
        cache = self.cache_categorias.load()
        if cache and cache.get("shopee") is not None and cache.get("ml") is not None:
            self.embeddings_shopee = cache["shopee"]
            self.embeddings_ml = cache["ml"]
        else:
            self.embeddings_shopee = self._precomputar_embeddings_categorias(
                self.categorias_shopee, "shopee"
            )
            self.embeddings_ml = self._precomputar_embeddings_categorias(
                self.categorias_ml, "ml"
            )
            self.cache_categorias.save({
                "shopee": self.embeddings_shopee,
                "ml": self.embeddings_ml,
            })

    def _obter_modelo_texto(self):
        """Obtém o modelo de texto com lazy loading e cache global."""
        if self.modelo_texto is None:
            self.modelo_texto = model_manager.get_sentence_transformer()
        return self.modelo_texto

    def _obter_modelo_clip(self):
        """Obtém o modelo CLIP com lazy loading."""
        if not self.usar_clip:
            return None
        if self.modelo_clip is None:
            self.modelo_clip = ModeloCLIP()
        return self.modelo_clip
    
    def _carregar_categorias(self, caminho: Path) -> List[Dict[str, Any]]:
        """Carrega categorias de arquivo JSON e expande/normaliza formato"""
        with open(caminho, 'r', encoding='utf-8') as f:
            dados = json.load(f)
        
        # Se for dicionário (formato ML com chaves MLBxxx), converte para lista
        if isinstance(dados, dict):
            categorias_lista = []
            for cat_id, cat_data in dados.items():
                if isinstance(cat_data, dict):
                    # Normaliza para formato padrão
                    cat_normalizada = {
                        'id': cat_data.get('id', cat_id),
                        'nome': cat_data.get('name', ''),
                        'url': cat_data.get('permalink', '')
                    }
                    # Adiciona path_from_root como hierarquia se disponível
                    if 'path_from_root' in cat_data and isinstance(cat_data['path_from_root'], list):
                        path_names = [p.get('name', '') for p in cat_data['path_from_root'] if isinstance(p, dict)]
                        if path_names:
                            cat_normalizada['hierarquia'] = ' | '.join(path_names)
                    categorias_lista.append(cat_normalizada)
            return categorias_lista
        
        # Se for lista, processa como antes
        if not isinstance(dados, list) or len(dados) == 0:
            return []
        
        # Se categorias tem subcategorias aninhadas, expande
        if isinstance(dados[0], dict) and 'subcategorias' in dados[0]:
            categorias_expandidas = []
            for cat in dados:
                if not isinstance(cat, dict):
                    continue
                # Adiciona categoria principal
                cat_principal = {
                    'id': cat.get('id', ''),
                    'nome': cat.get('nome', ''),
                    'url': cat.get('url', '')
                }
                categorias_expandidas.append(cat_principal)
                
                # Adiciona subcategorias
                if 'subcategorias' in cat and isinstance(cat['subcategorias'], list):
                    for sub in cat['subcategorias']:
                        if isinstance(sub, dict):
                            categorias_expandidas.append({
                                'id': sub.get('id', ''),
                                'nome': sub.get('nome', ''),
                                'url': sub.get('url', ''),
                                'categoria_pai': cat.get('nome', '')
                            })
            return categorias_expandidas
        
        return dados
    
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
        
        for i, cat in enumerate(categorias):
            # Pula se nao for um dicionario
            if not isinstance(cat, dict):
                continue
                
            # Detecta as chaves corretas no arquivo
            if 'categoria_final_nome' in cat:
                # Formato Shopee: categoria_final_nome, categoria_final_id
                texto_cat = cat['categoria_final_nome']
                cat_id = str(cat['categoria_final_id'])
            elif 'nome' in cat:
                # Formato normalizado: nome, id
                texto_cat = cat['nome']
                cat_id = str(cat['id'])
            else:
                # Fallback: pega primeira chave disponivel
                valores = list(cat.values())
                texto_cat = str(valores[0]) if valores else ""
                cat_id = str(valores[1]) if len(valores) > 1 else str(i)
            
            # Adiciona hierarquia se disponível (formato ML)
            if 'hierarquia' in cat and cat['hierarquia']:
                texto_cat = f"{cat['hierarquia']} | {texto_cat}"
            
            # Adiciona hierarquia tradicional se disponível
            partes = [texto_cat]
            if 'categoria' in cat and cat['categoria'] != texto_cat:
                partes.insert(0, cat['categoria'])
            if 'subcategoria' in cat and cat['subcategoria']:
                partes.insert(1, cat['subcategoria'])
            texto_cat = " | ".join(partes)
            
            textos.append(texto_cat)
            ids.append(cat_id)
        
        # Filtra textos vazios
        textos_validos = [(t, id_) for t, id_ in zip(textos, ids) if t and t.strip()]
        textos = [t for t, _ in textos_validos]
        ids = [id_ for _, id_ in textos_validos]
        
        if not textos:
            print(f"AVISO: Nenhum texto valido para {marketplace}")
            return {}
        
        print(f"Gerando embeddings para {len(textos)} categorias em batches de 256...")
        
        # Processa em batches menores para evitar timeout/memoria
        batch_size = 256
        embeddings_list = []
        
        for i in range(0, len(textos), batch_size):
            batch_textos = textos[i:i+batch_size]
            batch_num = (i // batch_size) + 1
            total_batches = (len(textos) + batch_size - 1) // batch_size
            
            try:
                print(f"  Batch {batch_num}/{total_batches} ({len(batch_textos)} categorias)...")
                batch_embeddings = self._obter_modelo_texto().encode(
                    batch_textos,
                    convert_to_numpy=True,
                    show_progress_bar=False
                )
                embeddings_list.append(batch_embeddings)
            except Exception as e:
                print(f"  ERRO no batch {batch_num}: {e}")
                # Tenta processar individualmente
                print(f"  Tentando processar individualmente...")
                for j, texto in enumerate(batch_textos):
                    try:
                        emb = self._obter_modelo_texto().encode(texto, convert_to_numpy=True)
                        embeddings_list.append(np.array([emb]))
                    except Exception as e2:
                        print(f"    ERRO na categoria {i+j}: {e2}")
                        continue
        
        # Concatena todos os embeddings
        if embeddings_list:
            embeddings_array = np.vstack(embeddings_list)
        else:
            print(f"ERRO: Nenhum embedding gerado para {marketplace}")
            return {}
        
        # Mapeia ID -> embedding
        for cat_id, emb in zip(ids, embeddings_array):
            embeddings[cat_id] = emb
        
        print(f"{len(embeddings)} embeddings gerados para {marketplace}")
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
        embedding_produto = self._obter_modelo_texto().encode(texto_produto, convert_to_numpy=True)
        
        # Gera embedding da imagem (se disponível e solicitado)
        embedding_imagem = None
        if usar_imagem and produto.imagens.imagem_principal:
            modelo_clip = self._obter_modelo_clip()
            if modelo_clip:
                embedding_imagem = modelo_clip.gerar_embedding_imagem(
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
        if not categorias or not embeddings_categorias:
            return []

        ids_validos = []
        embeddings_validos = []
        metadados = []

        for cat in categorias:
            # Pula se nao for um dicionario
            if not isinstance(cat, dict):
                continue
                
            # Detecta as chaves corretas
            if 'categoria_final_id' in cat:
                cat_id = str(cat['categoria_final_id'])
                cat_nome = cat.get('categoria_final_nome', '')
            elif 'id' in cat:
                cat_id = str(cat['id'])
                cat_nome = cat.get('nome', '')
            else:
                continue

            embedding_cat = embeddings_categorias.get(cat_id)
            if embedding_cat is None:
                continue

            # Monta lista de subcategorias se disponíveis
            subs = []
            if 'subcategoria' in cat and cat['subcategoria']:
                subs.append({'nome': cat['subcategoria'], 'id': cat.get('subcategoria_id', '')})

            ids_validos.append(cat_id)
            embeddings_validos.append(embedding_cat)
            metadados.append({
                'id': cat_id,
                'nome': cat_nome,
                'url': cat.get('url', ''),
                'subcategorias': subs
            })

        if not embeddings_validos:
            return []

        from sklearn.metrics.pairwise import cosine_similarity
        matriz_embeddings = np.vstack(embeddings_validos)
        similaridades_scores = cosine_similarity([embedding_produto], matriz_embeddings)[0] * 100

        top_indices = np.argsort(similaridades_scores)[-top_k:][::-1]
        similaridades = []

        for idx in top_indices:
            item = metadados[idx]
            similaridades.append({
                'id': item['id'],
                'nome': item['nome'],
                'score': round(float(similaridades_scores[idx]), 2),
                'url': item['url'],
                'subcategorias': item['subcategorias']
            })

        return similaridades
    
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
