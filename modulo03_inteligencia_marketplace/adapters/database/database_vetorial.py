"""
Database Vetorial - ChromaDB para busca rápida de produtos

Funcionalidades:
- Indexação de embeddings de texto e imagem
- Busca por similaridade < 100ms para 100k+ produtos
- Filtros por fornecedor, categoria, faixa de preço
- Persistência em disco
"""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import json
import sys

ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.core.produto_unificado import ProdutoUnificado


class DatabaseVetorial:
    """
    Database vetorial usando ChromaDB
    
    Collections:
    - produtos_texto: Embeddings de títulos/descrições (Sentence Transformer)
    - produtos_imagem: Embeddings de imagens (CLIP)
    """
    
    def __init__(self, caminho_db: Path):
        """
        Inicializa database vetorial
        
        Args:
            caminho_db: Diretório para persistência do ChromaDB
        """
        self.caminho_db = caminho_db
        caminho_db.mkdir(parents=True, exist_ok=True)
        
        # Inicializa ChromaDB com persistência e otimizações
        self.client = chromadb.PersistentClient(
            path=str(caminho_db),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True,
                chroma_db_impl="duckdb+parquet",  # ✅ Mais rápido
                persist_directory=str(caminho_db)
            )
        )
        
        # Collections
        self.collection_texto = self._criar_collection(
            "produtos_texto",
            "Embeddings de texto (Sentence Transformer - 384 dim)"
        )
        
        self.collection_imagem = self._criar_collection(
            "produtos_imagem",
            "Embeddings de imagem (CLIP - 512 dim)"
        )
    
    def _criar_collection(self, nome: str, descricao: str):
        """Cria ou obtém collection existente"""
        try:
            return self.client.get_collection(name=nome)
        except:
            return self.client.create_collection(
                name=nome,
                metadata={"description": descricao}
            )
    
    def adicionar_produto(self, produto: ProdutoUnificado):
        """
        Adiciona produto ao database vetorial
        
        Args:
            produto: Produto com embeddings já computados
        """
        # Metadados do produto (para filtros)
        metadados = {
            "fornecedor": produto.fornecedor,
            "titulo": produto.titulo[:500],  # ChromaDB limita metadados
            "preco": produto.preco.preco_efetivo(),
            "categoria_fornecedor": produto.categoria_fornecedor or "",
            "categoria_shopee": produto.categorizacao.categoria_shopee or "",
            "categoria_ml": produto.categorizacao.categoria_ml or "",
            "tem_imagem": "sim" if produto.imagens.imagem_principal else "nao",
            "tem_ean": "sim" if produto.codigos.ean13 else "nao"
        }
        
        # Adiciona embedding de texto
        if produto.embeddings.embedding_texto:
            self.collection_texto.add(
                ids=[produto.id_interno],
                embeddings=[produto.embeddings.embedding_texto],
                metadatas=[metadados],
                documents=[produto.texto_para_embedding()]
            )
        
        # Adiciona embedding de imagem (se disponível)
        if produto.embeddings.embedding_imagem:
            self.collection_imagem.add(
                ids=[produto.id_interno],
                embeddings=[produto.embeddings.embedding_imagem],
                metadatas=[metadados],
                documents=[produto.titulo]
            )
    
    def adicionar_produtos_lote(self, produtos: List[ProdutoUnificado], batch_size: int = 100):
        """
        Adiciona múltiplos produtos em lote (mais eficiente)
        
        Args:
            produtos: Lista de produtos
            batch_size: Tamanho do lote para inserção
        """
        total = len(produtos)
        
        for i in range(0, total, batch_size):
            batch = produtos[i:i + batch_size]
            
            # Prepara dados do batch
            ids_texto = []
            embeddings_texto = []
            metadados_texto = []
            documentos_texto = []
            
            ids_imagem = []
            embeddings_imagem = []
            metadados_imagem = []
            documentos_imagem = []
            
            for produto in batch:
                metadados = {
                    "fornecedor": produto.fornecedor,
                    "titulo": produto.titulo[:500],
                    "preco": produto.preco.preco_efetivo(),
                    "categoria_fornecedor": produto.categoria_fornecedor or "",
                    "categoria_shopee": produto.categorizacao.categoria_shopee or "",
                    "categoria_ml": produto.categorizacao.categoria_ml or "",
                    "tem_imagem": "sim" if produto.imagens.imagem_principal else "nao",
                    "tem_ean": "sim" if produto.codigos.ean13 else "nao"
                }
                
                # Texto
                if produto.embeddings.embedding_texto:
                    ids_texto.append(produto.id_interno)
                    embeddings_texto.append(produto.embeddings.embedding_texto)
                    metadados_texto.append(metadados)
                    documentos_texto.append(produto.texto_para_embedding())
                
                # Imagem
                if produto.embeddings.embedding_imagem:
                    ids_imagem.append(produto.id_interno)
                    embeddings_imagem.append(produto.embeddings.embedding_imagem)
                    metadados_imagem.append(metadados)
                    documentos_imagem.append(produto.titulo)
            
            # Insere batch de texto
            if ids_texto:
                self.collection_texto.add(
                    ids=ids_texto,
                    embeddings=embeddings_texto,
                    metadatas=metadados_texto,
                    documents=documentos_texto
                )
            
            # Insere batch de imagem
            if ids_imagem:
                self.collection_imagem.add(
                    ids=ids_imagem,
                    embeddings=embeddings_imagem,
                    metadatas=metadados_imagem,
                    documents=documentos_imagem
                )
            
            print(f"✓ Inseridos {min(i + batch_size, total)}/{total} produtos")
    
    def buscar_similares_texto(self,
                               query_embedding: List[float],
                               n_resultados: int = 10,
                               filtros: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Busca produtos similares por embedding de texto
        
        Args:
            query_embedding: Embedding da query (384 dim)
            n_resultados: Número de resultados
            filtros: Filtros opcionais (ex: {"fornecedor": "Emilar"})
        
        Returns:
            Lista de dicionários com {id, distancia, metadados, documento}
        """
        # Prepara filtros ChromaDB
        where = None
        if filtros:
            where = {}
            for key, value in filtros.items():
                if isinstance(value, (int, float)):
                    where[key] = value
                else:
                    where[key] = {"$eq": value}
        
        # Busca
        resultados = self.collection_texto.query(
            query_embeddings=[query_embedding],
            n_results=n_resultados,
            where=where
        )
        
        # Formata resultados
        produtos_similares = []
        if resultados['ids'] and resultados['ids'][0]:
            for i, id_produto in enumerate(resultados['ids'][0]):
                produtos_similares.append({
                    'id': id_produto,
                    'distancia': resultados['distances'][0][i],
                    'similaridade': 100 - (resultados['distances'][0][i] * 100),  # Converte para %
                    'metadados': resultados['metadatas'][0][i],
                    'documento': resultados['documents'][0][i]
                })
        
        return produtos_similares
    
    def buscar_similares_imagem(self,
                                query_embedding: List[float],
                                n_resultados: int = 10,
                                filtros: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Busca produtos similares por embedding de imagem (CLIP)"""
        where = None
        if filtros:
            where = {}
            for key, value in filtros.items():
                if isinstance(value, (int, float)):
                    where[key] = value
                else:
                    where[key] = {"$eq": value}
        
        resultados = self.collection_imagem.query(
            query_embeddings=[query_embedding],
            n_results=n_resultados,
            where=where
        )
        
        produtos_similares = []
        if resultados['ids'] and resultados['ids'][0]:
            for i, id_produto in enumerate(resultados['ids'][0]):
                produtos_similares.append({
                    'id': id_produto,
                    'distancia': resultados['distances'][0][i],
                    'similaridade': 100 - (resultados['distances'][0][i] * 100),
                    'metadados': resultados['metadados'][0][i],
                    'documento': resultados['documents'][0][i]
                })
        
        return produtos_similares
    
    def buscar_por_texto(self,
                        query_texto: str,
                        modelo_embedding,
                        n_resultados: int = 10,
                        filtros: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Busca produtos por texto natural (gera embedding automaticamente)
        
        Args:
            query_texto: Texto da busca (ex: "garrafa térmica azul")
            modelo_embedding: Instância de ModeloSentenceTransformer
            n_resultados: Número de resultados
            filtros: Filtros opcionais
        
        Returns:
            Lista de produtos similares
        """
        # Gera embedding da query
        embedding_query = modelo_embedding.gerar_embedding(query_texto)
        
        # Busca
        return self.buscar_similares_texto(
            query_embedding=embedding_query.tolist(),
            n_resultados=n_resultados,
            filtros=filtros
        )
    
    def buscar_por_faixa_preco(self,
                               preco_min: float,
                               preco_max: float,
                               n_resultados: int = 100) -> List[Dict[str, Any]]:
        """
        Busca produtos por faixa de preço
        
        NOTA: ChromaDB tem limitações em filtros numéricos complexos.
        Para queries mais avançadas, considere usar SQLite + embeddings.
        """
        # ChromaDB não suporta range queries diretamente
        # Solução: buscar todos e filtrar em Python
        resultados = self.collection_texto.get(
            limit=n_resultados * 10  # Busca mais para compensar filtro
        )
        
        produtos_filtrados = []
        for i, metadados in enumerate(resultados['metadatas']):
            preco = metadados.get('preco', 0)
            if preco_min <= preco <= preco_max:
                produtos_filtrados.append({
                    'id': resultados['ids'][i],
                    'metadados': metadados,
                    'documento': resultados['documents'][i]
                })
                
                if len(produtos_filtrados) >= n_resultados:
                    break
        
        return produtos_filtrados
    
    def obter_estatisticas(self) -> Dict[str, Any]:
        """Retorna estatísticas do database"""
        count_texto = self.collection_texto.count()
        count_imagem = self.collection_imagem.count()
        
        return {
            'total_produtos_texto': count_texto,
            'total_produtos_imagem': count_imagem,
            'cobertura_imagem_pct': (count_imagem / count_texto * 100) if count_texto > 0 else 0,
            'caminho_db': str(self.caminho_db)
        }
    
    def limpar_database(self):
        """Remove todos os dados (use com cuidado!)"""
        self.client.delete_collection("produtos_texto")
        self.client.delete_collection("produtos_imagem")
        
        # Recria collections
        self.collection_texto = self._criar_collection(
            "produtos_texto",
            "Embeddings de texto (Sentence Transformer - 384 dim)"
        )
        self.collection_imagem = self._criar_collection(
            "produtos_imagem",
            "Embeddings de imagem (CLIP - 512 dim)"
        )
    
    def exportar_metadados(self, caminho_saida: Path):
        """Exporta metadados de todos os produtos para JSON"""
        resultados = self.collection_texto.get()
        
        dados = []
        for i, id_produto in enumerate(resultados['ids']):
            dados.append({
                'id': id_produto,
                'metadados': resultados['metadatas'][i],
                'documento': resultados['documents'][i]
            })
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        
        print(f"✓ Metadados exportados para {caminho_saida}")


class QueryOptimizer:
    """
    Otimizador de queries - combina busca vetorial com filtros tradicionais
    
    Para queries complexas que combinam:
    - Similaridade semântica (embeddings)
    - Filtros exatos (fornecedor, categoria)
    - Ranges numéricos (preço, dimensões)
    """
    
    def __init__(self, db_vetorial: DatabaseVetorial):
        self.db = db_vetorial
    
    def buscar_produtos_marketplace(self,
                                    query_texto: str,
                                    modelo_embedding,
                                    marketplace: str,
                                    categoria: Optional[str] = None,
                                    preco_max: Optional[float] = None,
                                    n_resultados: int = 20) -> List[Dict[str, Any]]:
        """
        Busca otimizada para matching com marketplace
        
        Args:
            query_texto: Texto do produto marketplace
            modelo_embedding: Modelo de embeddings
            marketplace: "shopee" ou "mercado_livre"
            categoria: Categoria específica (opcional)
            preco_max: Preço máximo (opcional)
            n_resultados: Número de resultados
        
        Returns:
            Produtos fornecedores similares ao produto marketplace
        """
        # Gera embedding
        embedding = modelo_embedding.gerar_embedding(query_texto)
        
        # Busca inicial (mais resultados para filtrar depois)
        resultados_iniciais = self.db.buscar_similares_texto(
            query_embedding=embedding.tolist(),
            n_resultados=n_resultados * 3
        )
        
        # Filtra por categoria se especificada
        if categoria:
            campo_categoria = f"categoria_{marketplace}"
            resultados_iniciais = [
                r for r in resultados_iniciais
                if r['metadados'].get(campo_categoria, '').lower() == categoria.lower()
            ]
        
        # Filtra por preço se especificado
        if preco_max:
            resultados_iniciais = [
                r for r in resultados_iniciais
                if r['metadados'].get('preco', float('inf')) <= preco_max
            ]
        
        # Retorna top N
        return resultados_iniciais[:n_resultados]
    
    def buscar_duplicatas(self,
                         produto: ProdutoUnificado,
                         threshold_similaridade: float = 95.0) -> List[Dict[str, Any]]:
        """
        Encontra possíveis duplicatas de um produto
        
        Args:
            produto: Produto para verificar duplicatas
            threshold_similaridade: Similaridade mínima (0-100)
        
        Returns:
            Lista de possíveis duplicatas
        """
        if not produto.embeddings.embedding_texto:
            return []
        
        # Busca produtos muito similares
        similares = self.db.buscar_similares_texto(
            query_embedding=produto.embeddings.embedding_texto,
            n_resultados=20
        )
        
        # Filtra por threshold e remove o próprio produto
        duplicatas = [
            s for s in similares
            if s['similaridade'] >= threshold_similaridade and s['id'] != produto.id_interno
        ]
        
        return duplicatas
