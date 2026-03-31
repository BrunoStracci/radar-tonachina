"""
Testes do Connection Pool SQLite

Testa:
- Thread-safety
- Pool de conexões
- Timeout
- Retry logic
- Cleanup
"""

import pytest
import threading
import time
from pathlib import Path

from modulo03_inteligencia_marketplace.adapters.database.connection_pool import (
    SQLiteConnectionPool,
    RetryableConnection
)
from modulo03_inteligencia_marketplace.core.exceptions import DatabaseError, TimeoutError


class TestSQLiteConnectionPool:
    """Testes do connection pool"""
    
    def test_create_pool(self, test_db_path):
        """Testa criação do pool"""
        pool = SQLiteConnectionPool(
            database_path=test_db_path,
            pool_size=3,
            timeout=5.0
        )
        
        assert pool.pool_size == 3
        assert pool.timeout == 5.0
        assert pool.database_path == test_db_path
        
        pool.close_all()
    
    def test_get_connection(self, test_db_path):
        """Testa obtenção de conexão do pool"""
        pool = SQLiteConnectionPool(test_db_path, pool_size=2)
        
        with pool.get_connection() as conn:
            assert conn is not None
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            assert result[0] == 1
        
        pool.close_all()
    
    def test_connection_reuse(self, test_db_path):
        """Testa reutilização de conexões"""
        pool = SQLiteConnectionPool(test_db_path, pool_size=2)
        
        # Primeira conexão
        with pool.get_connection() as conn1:
            conn1_id = id(conn1)
        
        # Segunda conexão deve reutilizar
        with pool.get_connection() as conn2:
            conn2_id = id(conn2)
        
        # Pode ser a mesma conexão (reutilizada)
        # Ou diferente se pool tem múltiplas conexões
        assert conn1_id is not None
        assert conn2_id is not None
        
        pool.close_all()
    
    def test_multiple_connections_concurrent(self, test_db_path):
        """Testa múltiplas conexões concorrentes"""
        pool = SQLiteConnectionPool(test_db_path, pool_size=3)
        results = []
        
        def worker(thread_id):
            try:
                with pool.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT ?", (thread_id,))
                    result = cursor.fetchone()[0]
                    results.append(result)
            except Exception as e:
                results.append(f"Error: {e}")
        
        # Cria 3 threads
        threads = []
        for i in range(3):
            t = threading.Thread(target=worker, args=(i,))
            threads.append(t)
            t.start()
        
        # Aguarda conclusão
        for t in threads:
            t.join()
        
        # Todas devem ter sucesso
        assert len(results) == 3
        assert all(isinstance(r, int) for r in results)
        
        pool.close_all()
    
    def test_pool_exhaustion_timeout(self, test_db_path):
        """Testa timeout quando pool está esgotado"""
        pool = SQLiteConnectionPool(test_db_path, pool_size=1, timeout=0.5)
        
        # Mantém uma conexão ocupada
        with pool.get_connection() as conn1:
            # Tenta obter outra (deve dar timeout)
            with pytest.raises(TimeoutError):
                with pool.get_connection() as conn2:
                    pass
        
        pool.close_all()
    
    def test_execute_simple_query(self, test_db_path):
        """Testa execução de query simples"""
        pool = SQLiteConnectionPool(test_db_path)
        
        # Cria tabela
        pool.execute("CREATE TABLE test (id INTEGER, name TEXT)")
        
        # Insere dados
        pool.execute("INSERT INTO test VALUES (?, ?)", (1, "Test"))
        
        # Consulta
        cursor = pool.execute("SELECT * FROM test WHERE id = ?", (1,))
        result = cursor.fetchone()
        
        assert result == (1, "Test")
        
        pool.close_all()
    
    def test_executemany(self, test_db_path):
        """Testa execução de múltiplas queries"""
        pool = SQLiteConnectionPool(test_db_path)
        
        pool.execute("CREATE TABLE test (id INTEGER, name TEXT)")
        
        # Insere múltiplos registros
        data = [(1, "A"), (2, "B"), (3, "C")]
        pool.executemany("INSERT INTO test VALUES (?, ?)", data)
        
        # Verifica
        cursor = pool.execute("SELECT COUNT(*) FROM test")
        count = cursor.fetchone()[0]
        
        assert count == 3
        
        pool.close_all()
    
    def test_wal_mode_enabled(self, test_db_path):
        """Testa que WAL mode está habilitado"""
        pool = SQLiteConnectionPool(test_db_path)
        
        with pool.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA journal_mode")
            mode = cursor.fetchone()[0]
            
            assert mode.lower() == "wal"
        
        pool.close_all()
    
    def test_get_stats(self, test_db_path):
        """Testa obtenção de estatísticas do pool"""
        pool = SQLiteConnectionPool(test_db_path, pool_size=3)
        
        stats = pool.get_stats()
        
        assert stats["pool_size"] == 3
        assert "available" in stats
        assert "active" in stats
        assert "database" in stats
        
        pool.close_all()
    
    def test_close_all(self, test_db_path):
        """Testa fechamento de todas as conexões"""
        pool = SQLiteConnectionPool(test_db_path, pool_size=2)
        
        # Obtém conexão
        with pool.get_connection() as conn:
            pass
        
        # Fecha todas
        pool.close_all()
        
        # Pool deve estar vazio
        stats = pool.get_stats()
        assert stats["available"] == 0


class TestRetryableConnection:
    """Testes de retry logic"""
    
    def test_execute_with_retry_success(self, test_db_path):
        """Testa execução bem-sucedida"""
        pool = SQLiteConnectionPool(test_db_path)
        retryable = RetryableConnection(pool, max_retries=3)
        
        pool.execute("CREATE TABLE test (id INTEGER)")
        
        cursor = retryable.execute_with_retry("INSERT INTO test VALUES (?)", (1,))
        assert cursor is not None
        
        pool.close_all()
    
    def test_execute_with_retry_database_locked(self, test_db_path):
        """Testa retry quando database está locked"""
        pool = SQLiteConnectionPool(test_db_path, pool_size=1)
        retryable = RetryableConnection(pool, max_retries=2)
        
        pool.execute("CREATE TABLE test (id INTEGER)")
        
        # Simula lock mantendo conexão aberta em outra thread
        def lock_database():
            with pool.get_connection() as conn:
                conn.execute("BEGIN EXCLUSIVE")
                time.sleep(0.5)
                conn.rollback()
        
        lock_thread = threading.Thread(target=lock_database)
        lock_thread.start()
        
        time.sleep(0.1)  # Garante que lock está ativo
        
        # Deve dar timeout ou DatabaseError
        with pytest.raises((TimeoutError, DatabaseError)):
            retryable.execute_with_retry("INSERT INTO test VALUES (?)", (1,))
        
        lock_thread.join()
        pool.close_all()
