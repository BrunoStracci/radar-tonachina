"""
Testes do Rate Limiter

Testa:
- Limites por IP
- Limites por usuário
- Sliding window
- Headers de retry-after
- Cleanup de entradas antigas
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from fastapi import Request, HTTPException

from modulo03_inteligencia_marketplace.api.rate_limiter import RateLimiter


class TestRateLimiter:
    """Testes do rate limiter"""
    
    @pytest.fixture
    def rate_limiter(self):
        """Instância limpa do rate limiter"""
        limiter = RateLimiter()
        limiter.requests.clear()
        return limiter
    
    @pytest.fixture
    def mock_request(self):
        """Mock de request FastAPI"""
        class MockRequest:
            def __init__(self, ip="127.0.0.1"):
                self.client = type('obj', (object,), {'host': ip})
                self.headers = {}
        
        return MockRequest()
    
    @pytest.mark.asyncio
    async def test_rate_limit_within_limit(self, rate_limiter, mock_request):
        """Testa requests dentro do limite"""
        # Configura limite baixo para teste
        rate_limiter.limits["test_limit"] = 5
        
        # Faz 5 requests (dentro do limite)
        for i in range(5):
            result = await rate_limiter.check_rate_limit(
                mock_request,
                "test_limit",
                f"user_{i}"
            )
            assert result is True
    
    @pytest.mark.asyncio
    async def test_rate_limit_exceeds_limit(self, rate_limiter, mock_request):
        """Testa quando excede o limite"""
        # Configura limite baixo
        rate_limiter.limits["test_limit"] = 3
        
        # Faz 3 requests (OK)
        for i in range(3):
            await rate_limiter.check_rate_limit(
                mock_request,
                "test_limit",
                "same_user"
            )
        
        # 4ª request deve falhar
        with pytest.raises(HTTPException) as exc_info:
            await rate_limiter.check_rate_limit(
                mock_request,
                "test_limit",
                "same_user"
            )
        
        assert exc_info.value.status_code == 429
        assert "rate limit excedido" in exc_info.value.detail.lower()
        assert "Retry-After" in exc_info.value.headers
    
    @pytest.mark.asyncio
    async def test_rate_limit_different_users(self, rate_limiter, mock_request):
        """Testa que usuários diferentes têm limites separados"""
        rate_limiter.limits["test_limit"] = 2
        
        # User 1 faz 2 requests (OK)
        await rate_limiter.check_rate_limit(mock_request, "test_limit", "user1")
        await rate_limiter.check_rate_limit(mock_request, "test_limit", "user1")
        
        # User 2 ainda pode fazer requests
        result = await rate_limiter.check_rate_limit(mock_request, "test_limit", "user2")
        assert result is True
    
    @pytest.mark.asyncio
    async def test_rate_limit_sliding_window(self, rate_limiter, mock_request):
        """Testa sliding window (requests antigas expiram)"""
        rate_limiter.limits["test_limit"] = 2
        
        # Adiciona request antiga manualmente
        old_time = datetime.utcnow() - timedelta(hours=2)
        rate_limiter.requests["test_limit:user1"] = [(old_time, 1)]
        
        # Nova request deve funcionar (antiga expirou)
        result = await rate_limiter.check_rate_limit(
            mock_request,
            "test_limit",
            "user1"
        )
        assert result is True
    
    @pytest.mark.asyncio
    async def test_cleanup_old_entries(self, rate_limiter):
        """Testa limpeza de entradas antigas"""
        # Adiciona entradas antigas
        old_time = datetime.utcnow() - timedelta(hours=3)
        rate_limiter.requests["old_key"] = [(old_time, 1)]
        
        # Adiciona entrada recente
        recent_time = datetime.utcnow()
        rate_limiter.requests["recent_key"] = [(recent_time, 1)]
        
        # Executa cleanup
        await rate_limiter.cleanup_old_entries()
        
        # Entrada antiga deve ter sido removida
        assert "old_key" not in rate_limiter.requests
        # Entrada recente deve permanecer
        assert "recent_key" in rate_limiter.requests
    
    def test_get_client_ip_direct(self, rate_limiter):
        """Testa obtenção de IP direto"""
        class MockRequest:
            client = type('obj', (object,), {'host': '192.168.1.1'})
            headers = {}
        
        ip = rate_limiter._get_client_ip(MockRequest())
        assert ip == '192.168.1.1'
    
    def test_get_client_ip_forwarded(self, rate_limiter):
        """Testa obtenção de IP via X-Forwarded-For"""
        class MockRequest:
            client = type('obj', (object,), {'host': '127.0.0.1'})
            headers = {"X-Forwarded-For": "203.0.113.1, 198.51.100.1"}
        
        ip = rate_limiter._get_client_ip(MockRequest())
        assert ip == '203.0.113.1'  # Primeiro IP da lista
    
    def test_get_client_ip_real_ip(self, rate_limiter):
        """Testa obtenção de IP via X-Real-IP"""
        class MockRequest:
            client = type('obj', (object,), {'host': '127.0.0.1'})
            headers = {"X-Real-IP": "203.0.113.5"}
        
        ip = rate_limiter._get_client_ip(MockRequest())
        assert ip == '203.0.113.5'
    
    def test_get_stats(self, rate_limiter):
        """Testa obtenção de estatísticas"""
        # Adiciona algumas entradas
        rate_limiter.requests["key1"] = [(datetime.utcnow(), 1)]
        rate_limiter.requests["key2"] = [(datetime.utcnow(), 2)]
        
        stats = rate_limiter.get_stats()
        
        assert stats["total_keys"] == 2
        assert stats["total_requests_tracked"] == 3
        assert "limits" in stats


@pytest.mark.api
class TestRateLimiterAPI:
    """Testes de rate limiting via API"""
    
    def test_rate_limit_on_endpoint(self, api_client):
        """Testa rate limiting em endpoint real"""
        # Faz múltiplas requests ao health check
        responses = []
        for i in range(150):  # Acima do limite padrão (100/min)
            response = api_client.get("/health")
            responses.append(response.status_code)
        
        # Pelo menos uma deve ter sido bloqueada
        assert 429 in responses
    
    def test_rate_limit_retry_after_header(self, api_client):
        """Testa presença do header Retry-After"""
        # Força rate limit
        for i in range(150):
            response = api_client.get("/health")
            if response.status_code == 429:
                assert "Retry-After" in response.headers
                retry_after = int(response.headers["Retry-After"])
                assert retry_after > 0
                break
