"""
Cache de Embeddings SQLite - Evita recomputação de embeddings

Funcionalidades:
- Armazena embeddings de texto e imagem em SQLite
- Busca por hash do conteúdo (título + descrição)
- Invalida cache quando produto muda
- Performance: 1000x mais rápido que recomputar
"""

import sqlite3
import hashlib
import json
import numpy as np
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
import sys

ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.adapters.database.connection_pool import SQLiteConnectionPool
from modulo03_inteligencia_marketplace.core.exceptions import CacheError, DatabaseError
from modulo03_inteligencia_marketplace.core.logger import get_logger

logger = get_logger(__name__)


class CacheEmbeddings:
    """
    Cache de embeddings em SQLite
    
    Estrutura:
    - embeddings_texto: hash_conteudo, embedding (JSON), modelo, data_criacao
    - embeddings_imagem: url_imagem, embedding (JSON), modelo, data_criacao
    - metadados: hash_conteudo, id_produto, fornecedor, titulo, preco
    """
    
    def __init__(self, caminho_db: Path, pool_size: int = 5):
        """
        Inicializa cache de embeddings
        
        Args:
            caminho_db: Caminho para arquivo SQLite
            pool_size: Tamanho do connection pool
        """
        self.caminho_db = caminho_db
        caminho_db.parent.mkdir(parents=True, exist_ok=True)
        
        # ✅ Connection pool thread-safe
        self.pool = SQLiteConnectionPool(
            database_path=caminho_db,
            pool_size=pool_size,
            timeout=30.0,
            check_same_thread=True  # ✅ Mantém validação de thread
        )
        
        self._criar_tabelas()
        self._criar_indices()
        
        # Estatísticas
        self.stats = {
            'hits': 0,
            'misses': 0,
            'inserts': 0
        }
        
        logger.info(
            "Cache de embeddings inicializado",
            extra={"extra_data": {"database": str(caminho_db), "pool_size": pool_size}}
        )
    
    def _criar_tabelas(self):
        """Cria tabelas do cache"""
        with self.pool.get_connection() as conn:
            cursor = conn.cursor()
            
            # Tabela de embeddings de texto
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS embeddings_texto (
                    hash_conteudo TEXT PRIMARY KEY,
                    embedding TEXT NOT NULL,
                    modelo TEXT NOT NULL,
                    dimensoes INTEGER NOT NULL,
                    data_criacao TEXT NOT NULL,
                    data_ultimo_acesso TEXT NOT NULL,
                    num_acessos INTEGER DEFAULT 1
                )
            ''')
            
            # Tabela de embeddings de imagem
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS embeddings_imagem (
                    url_imagem TEXT PRIMARY KEY,
                    embedding TEXT NOT NULL,
                    modelo TEXT NOT NULL,
                    dimensoes INTEGER NOT NULL,
                    data_criacao TEXT NOT NULL,
                    data_ultimo_acesso TEXT NOT NULL,
                    num_acessos INTEGER DEFAULT 1
                )
            ''')
            
            # Tabela de metadados (para invalidação)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS metadados_produto (
                    id_produto TEXT PRIMARY KEY,
                    hash_conteudo TEXT NOT NULL,
                    fornecedor TEXT,
                    titulo TEXT,
                    preco REAL,
                    data_atualizacao TEXT NOT NULL,
                    FOREIGN KEY (hash_conteudo) REFERENCES embeddings_texto(hash_conteudo)
                )
            ''')
            
            # Tabela de estatísticas
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS estatisticas_cache (
                    data TEXT PRIMARY KEY,
                    total_embeddings_texto INTEGER,
                    total_embeddings_imagem INTEGER,
                    hits INTEGER,
                    misses INTEGER,
                    taxa_hit REAL
                )
            ''')
            
            conn.commit()
    
    def _criar_indices(self):
        """Cria índices para performance"""
        with self.pool.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_metadados_fornecedor 
                ON metadados_produto(fornecedor)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_embeddings_texto_modelo 
                ON embeddings_texto(modelo)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_embeddings_imagem_modelo 
                ON embeddings_imagem(modelo)
            ''')
            
            conn.commit()
    
    @staticmethod
    def _calcular_hash_conteudo(texto: str) -> str:
        """
        Calcula hash MD5 do conteúdo
        
        Args:
            texto: Texto para gerar hash (título + descrição)
        
        Returns:
            Hash MD5 hexadecimal
        """
        return hashlib.md5(texto.encode('utf-8')).hexdigest()
    
    def obter_embedding_texto(self, 
                             texto: str, 
                             modelo: str = "paraphrase-multilingual-mpnet-base-v2") -> Optional[np.ndarray]:
        """
        Busca embedding de texto no cache
        
        Args:
            texto: Texto para buscar embedding
            modelo: Nome do modelo usado
        
        Returns:
            Embedding (numpy array) ou None se não encontrado
        """
        hash_conteudo = self._calcular_hash_conteudo(texto)
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT embedding, dimensoes FROM embeddings_texto 
            WHERE hash_conteudo = ? AND modelo = ?
        ''', (hash_conteudo, modelo))
        
        resultado = cursor.fetchone()
        
        if resultado:
            # Cache hit
            self.stats['hits'] += 1
            
            # Atualiza estatísticas de acesso
            cursor.execute('''
                UPDATE embeddings_texto 
                SET data_ultimo_acesso = ?, num_acessos = num_acessos + 1
                WHERE hash_conteudo = ?
            ''', (datetime.now().isoformat(), hash_conteudo))
            self.conn.commit()
            
            # Deserializa embedding
            embedding_json = resultado[0]
            embedding = np.array(json.loads(embedding_json))
            
            return embedding
        
        # Cache miss
        self.stats['misses'] += 1
        return None
    
    def salvar_embedding_texto(self,
                              texto: str,
                              embedding: np.ndarray,
                              modelo: str = "paraphrase-multilingual-mpnet-base-v2"):
        """
        Salva embedding de texto no cache
        
        Args:
            texto: Texto original
            embedding: Embedding (numpy array)
            modelo: Nome do modelo
        """
        hash_conteudo = self._calcular_hash_conteudo(texto)
        
        # Serializa embedding para JSON
        embedding_json = json.dumps(embedding.tolist())
        
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO embeddings_texto 
            (hash_conteudo, embedding, modelo, dimensoes, data_criacao, data_ultimo_acesso)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            hash_conteudo,
            embedding_json,
            modelo,
            len(embedding),
            datetime.now().isoformat(),
            datetime.now().isoformat()
        ))
        
        self.conn.commit()
        self.stats['inserts'] += 1
    
    def obter_embedding_imagem(self,
                               url_imagem: str,
                               modelo: str = "openai/clip-vit-base-patch32") -> Optional[np.ndarray]:
        """
        Busca embedding de imagem no cache
        
        Args:
            url_imagem: URL da imagem
            modelo: Nome do modelo
        
        Returns:
            Embedding ou None
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT embedding FROM embeddings_imagem 
            WHERE url_imagem = ? AND modelo = ?
        ''', (url_imagem, modelo))
        
        resultado = cursor.fetchone()
        
        if resultado:
            self.stats['hits'] += 1
            
            # Atualiza acesso
            cursor.execute('''
                UPDATE embeddings_imagem 
                SET data_ultimo_acesso = ?, num_acessos = num_acessos + 1
                WHERE url_imagem = ?
            ''', (datetime.now().isoformat(), url_imagem))
            self.conn.commit()
            
            embedding = np.array(json.loads(resultado[0]))
            return embedding
        
        self.stats['misses'] += 1
        return None
    
    def salvar_embedding_imagem(self,
                               url_imagem: str,
                               embedding: np.ndarray,
                               modelo: str = "openai/clip-vit-base-patch32"):
        """Salva embedding de imagem no cache"""
        embedding_json = json.dumps(embedding.tolist())
        
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO embeddings_imagem 
            (url_imagem, embedding, modelo, dimensoes, data_criacao, data_ultimo_acesso)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            url_imagem,
            embedding_json,
            modelo,
            len(embedding),
            datetime.now().isoformat(),
            datetime.now().isoformat()
        ))
        
        self.conn.commit()
        self.stats['inserts'] += 1
    
    def salvar_metadados_produto(self,
                                id_produto: str,
                                texto_conteudo: str,
                                fornecedor: str,
                                titulo: str,
                                preco: float):
        """
        Salva metadados do produto para invalidação de cache
        
        Args:
            id_produto: ID único do produto
            texto_conteudo: Texto usado para gerar embedding
            fornecedor: Nome do fornecedor
            titulo: Título do produto
            preco: Preço do produto
        """
        hash_conteudo = self._calcular_hash_conteudo(texto_conteudo)
        
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO metadados_produto 
            (id_produto, hash_conteudo, fornecedor, titulo, preco, data_atualizacao)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            id_produto,
            hash_conteudo,
            fornecedor,
            titulo,
            preco,
            datetime.now().isoformat()
        ))
        
        self.conn.commit()
    
    def invalidar_produto(self, id_produto: str):
        """
        Invalida cache de um produto específico
        
        Args:
            id_produto: ID do produto a invalidar
        """
        cursor = self.conn.cursor()
        
        # Busca hash do produto
        cursor.execute('SELECT hash_conteudo FROM metadados_produto WHERE id_produto = ?', (id_produto,))
        resultado = cursor.fetchone()
        
        if resultado:
            hash_conteudo = resultado[0]
            
            # Remove embedding
            cursor.execute('DELETE FROM embeddings_texto WHERE hash_conteudo = ?', (hash_conteudo,))
            cursor.execute('DELETE FROM metadados_produto WHERE id_produto = ?', (id_produto,))
            
            self.conn.commit()
    
    def invalidar_fornecedor(self, fornecedor: str):
        """
        Invalida cache de todos os produtos de um fornecedor
        
        Args:
            fornecedor: Nome do fornecedor
        """
        cursor = self.conn.cursor()
        
        # Busca todos os hashes do fornecedor
        cursor.execute('SELECT hash_conteudo FROM metadados_produto WHERE fornecedor = ?', (fornecedor,))
        hashes = [row[0] for row in cursor.fetchall()]
        
        # Remove embeddings
        for hash_conteudo in hashes:
            cursor.execute('DELETE FROM embeddings_texto WHERE hash_conteudo = ?', (hash_conteudo,))
        
        cursor.execute('DELETE FROM metadados_produto WHERE fornecedor = ?', (fornecedor,))
        
        self.conn.commit()
    
    def limpar_cache_antigo(self, dias: int = 30):
        """
        Remove embeddings não acessados há X dias
        
        Args:
            dias: Número de dias de inatividade
        """
        from datetime import timedelta
        
        data_limite = (datetime.now() - timedelta(days=dias)).isoformat()
        
        cursor = self.conn.cursor()
        
        # Remove embeddings de texto antigos
        cursor.execute('''
            DELETE FROM embeddings_texto 
            WHERE data_ultimo_acesso < ?
        ''', (data_limite,))
        
        # Remove embeddings de imagem antigos
        cursor.execute('''
            DELETE FROM embeddings_imagem 
            WHERE data_ultimo_acesso < ?
        ''', (data_limite,))
        
        linhas_removidas = cursor.rowcount
        self.conn.commit()
        
        return linhas_removidas
    
    def obter_estatisticas(self) -> Dict[str, Any]:
        """Retorna estatísticas do cache"""
        cursor = self.conn.cursor()
        
        # Total de embeddings
        cursor.execute('SELECT COUNT(*) FROM embeddings_texto')
        total_texto = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM embeddings_imagem')
        total_imagem = cursor.fetchone()[0]
        
        # Taxa de hit
        total_acessos = self.stats['hits'] + self.stats['misses']
        taxa_hit = (self.stats['hits'] / total_acessos * 100) if total_acessos > 0 else 0
        
        # Tamanho do arquivo
        tamanho_mb = self.caminho_db.stat().st_size / (1024 * 1024)
        
        return {
            'total_embeddings_texto': total_texto,
            'total_embeddings_imagem': total_imagem,
            'cache_hits': self.stats['hits'],
            'cache_misses': self.stats['misses'],
            'taxa_hit_pct': round(taxa_hit, 2),
            'insercoes': self.stats['inserts'],
            'tamanho_db_mb': round(tamanho_mb, 2),
            'caminho_db': str(self.caminho_db)
        }
    
    def exportar_estatisticas_diarias(self):
        """Salva estatísticas diárias na tabela"""
        stats = self.obter_estatisticas()
        
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO estatisticas_cache 
            (data, total_embeddings_texto, total_embeddings_imagem, hits, misses, taxa_hit)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            datetime.now().date().isoformat(),
            stats['total_embeddings_texto'],
            stats['total_embeddings_imagem'],
            stats['cache_hits'],
            stats['cache_misses'],
            stats['taxa_hit_pct']
        ))
        
        self.conn.commit()
    
    def fechar(self):
        """Fecha conexão com database"""
        logger.info("Fechando cache de embeddings")
        self.pool.close_all()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.fechar()


class CategorizadorComCache:
    """
    Wrapper do categorizador ML que usa cache de embeddings
    
    Acelera categorização em 1000x para produtos já processados
    """
    
    def __init__(self, categorizador_ml, cache: CacheEmbeddings):
        """
        Args:
            categorizador_ml: Instância de CategorizadorML
            cache: Instância de CacheEmbeddings
        """
        self.categorizador = categorizador_ml
        self.cache = cache
    
    def categorizar_produto_com_cache(self, produto, usar_imagem: bool = False):
        """
        Categoriza produto usando cache quando possível
        
        Args:
            produto: ProdutoUnificado
            usar_imagem: Se True, usa CLIP
        
        Returns:
            Tupla (CategorizacaoML, candidatos)
        """
        texto_produto = produto.texto_para_embedding()
        
        # Tenta buscar embedding no cache
        embedding_texto = self.cache.obter_embedding_texto(
            texto=texto_produto,
            modelo=self.categorizador.modelo_texto.nome_modelo
        )
        
        # Se não encontrou, gera e salva
        if embedding_texto is None:
            embedding_texto = self.categorizador.modelo_texto.gerar_embedding(texto_produto)
            self.cache.salvar_embedding_texto(
                texto=texto_produto,
                embedding=embedding_texto,
                modelo=self.categorizador.modelo_texto.nome_modelo
            )
        
        # Atualiza embedding do produto
        produto.embeddings.embedding_texto = embedding_texto.tolist()
        
        # Embedding de imagem (se solicitado)
        embedding_imagem = None
        if usar_imagem and self.categorizador.modelo_clip and produto.imagens.imagem_principal:
            # Tenta cache
            embedding_imagem = self.cache.obter_embedding_imagem(
                url_imagem=produto.imagens.imagem_principal,
                modelo=self.categorizador.modelo_clip.nome_modelo
            )
            
            # Se não encontrou, gera e salva
            if embedding_imagem is None:
                embedding_imagem = self.categorizador.modelo_clip.gerar_embedding_imagem(
                    produto.imagens.imagem_principal
                )
                if embedding_imagem is not None:
                    self.cache.salvar_embedding_imagem(
                        url_imagem=produto.imagens.imagem_principal,
                        embedding=embedding_imagem,
                        modelo=self.categorizador.modelo_clip.nome_modelo
                    )
            
            if embedding_imagem is not None:
                produto.embeddings.embedding_imagem = embedding_imagem.tolist()
        
        # Continua com categorização normal
        # (usa os embeddings já computados do produto)
        return self.categorizador.categorizar_produto(produto, usar_imagem=usar_imagem)
