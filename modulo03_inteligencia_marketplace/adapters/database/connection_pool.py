"""
Connection Pool para SQLite - Solução thread-safe

Funcionalidades:
- Pool de conexões SQLite thread-safe
- Timeout configurável
- Retry automático
- Cleanup de conexões inativas
"""

import sqlite3
import threading
import time
from pathlib import Path
from typing import Optional
from contextlib import contextmanager
from queue import Queue, Empty
import sys

ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.core.exceptions import DatabaseError, TimeoutError
from modulo03_inteligencia_marketplace.core.logger import get_logger

logger = get_logger(__name__)


class SQLiteConnectionPool:
    """
    Pool de conexões SQLite thread-safe
    
    Cada thread obtém sua própria conexão do pool,
    evitando problemas de check_same_thread
    """
    
    def __init__(
        self,
        database_path: Path,
        pool_size: int = 5,
        timeout: float = 30.0,
        check_same_thread: bool = True
    ):
        """
        Args:
            database_path: Caminho do banco SQLite
            pool_size: Número máximo de conexões
            timeout: Timeout para obter conexão (segundos)
            check_same_thread: Validação de thread do SQLite
        """
        self.database_path = database_path
        self.pool_size = pool_size
        self.timeout = timeout
        self.check_same_thread = check_same_thread
        
        # Pool de conexões disponíveis
        self._pool: Queue = Queue(maxsize=pool_size)
        
        # Conexões ativas por thread
        self._active_connections = {}
        self._lock = threading.Lock()
        
        # Inicializa pool
        self._initialize_pool()
        
        logger.info(
            "Connection pool inicializado",
            extra={
                "extra_data": {
                    "database": str(database_path),
                    "pool_size": pool_size
                }
            }
        )
    
    def _initialize_pool(self):
        """Inicializa conexões do pool"""
        for _ in range(self.pool_size):
            try:
                conn = self._create_connection()
                self._pool.put(conn)
            except Exception as e:
                logger.error(
                    f"Erro ao criar conexão inicial: {e}",
                    exc_info=True
                )
    
    def _create_connection(self) -> sqlite3.Connection:
        """Cria nova conexão SQLite"""
        try:
            conn = sqlite3.connect(
                str(self.database_path),
                check_same_thread=self.check_same_thread,
                timeout=self.timeout
            )
            
            # Otimizações de performance
            conn.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA cache_size=-64000")  # 64MB cache
            conn.execute("PRAGMA temp_store=MEMORY")
            
            return conn
        
        except sqlite3.Error as e:
            raise DatabaseError(
                f"Erro ao criar conexão SQLite: {e}",
                details={"database": str(self.database_path)}
            )
    
    @contextmanager
    def get_connection(self):
        """
        Context manager para obter conexão do pool
        
        Uso:
            with pool.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(...)
        """
        thread_id = threading.get_ident()
        conn = None
        
        try:
            # Tenta obter conexão do pool
            try:
                conn = self._pool.get(timeout=self.timeout)
            except Empty:
                raise TimeoutError(
                    f"Timeout ao obter conexão do pool ({self.timeout}s)",
                    details={"pool_size": self.pool_size}
                )
            
            # Registra conexão ativa
            with self._lock:
                self._active_connections[thread_id] = conn
            
            yield conn
        
        except sqlite3.Error as e:
            logger.error(
                f"Erro SQLite: {e}",
                exc_info=True,
                extra={"extra_data": {"thread_id": thread_id}}
            )
            raise DatabaseError(
                f"Erro de database: {e}",
                details={"thread_id": thread_id}
            )
        
        finally:
            # Remove do registro de ativos
            with self._lock:
                self._active_connections.pop(thread_id, None)
            
            # Retorna conexão ao pool
            if conn:
                try:
                    self._pool.put(conn, block=False)
                except:
                    # Pool cheio, fecha conexão
                    conn.close()
    
    def execute(self, query: str, params: tuple = ()):
        """
        Executa query simples
        
        Args:
            query: SQL query
            params: Parâmetros da query
        
        Returns:
            Cursor com resultados
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            return cursor
    
    def executemany(self, query: str, params_list: list):
        """
        Executa query múltiplas vezes
        
        Args:
            query: SQL query
            params_list: Lista de parâmetros
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany(query, params_list)
            conn.commit()
    
    def close_all(self):
        """Fecha todas as conexões do pool"""
        logger.info("Fechando connection pool")
        
        # Fecha conexões ativas
        with self._lock:
            for conn in self._active_connections.values():
                try:
                    conn.close()
                except:
                    pass
            self._active_connections.clear()
        
        # Fecha conexões no pool
        while not self._pool.empty():
            try:
                conn = self._pool.get_nowait()
                conn.close()
            except:
                pass
    
    def get_stats(self) -> dict:
        """Retorna estatísticas do pool"""
        return {
            "pool_size": self.pool_size,
            "available": self._pool.qsize(),
            "active": len(self._active_connections),
            "database": str(self.database_path)
        }
    
    def __enter__(self):
        """Context manager support"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Cleanup ao sair do context"""
        self.close_all()


class RetryableConnection:
    """Wrapper de conexão com retry automático"""
    
    def __init__(self, pool: SQLiteConnectionPool, max_retries: int = 3):
        """
        Args:
            pool: Connection pool
            max_retries: Número máximo de tentativas
        """
        self.pool = pool
        self.max_retries = max_retries
    
    def execute_with_retry(self, query: str, params: tuple = ()):
        """
        Executa query com retry automático
        
        Args:
            query: SQL query
            params: Parâmetros
        
        Returns:
            Cursor com resultados
        """
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                return self.pool.execute(query, params)
            
            except sqlite3.OperationalError as e:
                last_error = e
                if "database is locked" in str(e):
                    # Database locked, aguarda e tenta novamente
                    wait_time = 0.1 * (2 ** attempt)  # Backoff exponencial
                    logger.warning(
                        f"Database locked, tentativa {attempt + 1}/{self.max_retries}",
                        extra={"extra_data": {"wait_time": wait_time}}
                    )
                    time.sleep(wait_time)
                else:
                    raise
        
        # Todas as tentativas falharam
        raise DatabaseError(
            f"Falha após {self.max_retries} tentativas: {last_error}",
            details={"query": query[:100]}
        )
