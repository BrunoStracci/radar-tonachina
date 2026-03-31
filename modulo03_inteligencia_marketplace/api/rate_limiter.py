"""
Rate Limiter - Proteção contra abuso de API

Funcionalidades:
- Limite por IP
- Limite por usuário
- Limite por endpoint
- Sliding window algorithm
"""

from fastapi import Request, HTTPException, status
from typing import Dict, Optional
from datetime import datetime, timedelta
from collections import defaultdict
import asyncio


class RateLimiter:
    """
    Rate limiter usando sliding window
    
    Limites padrão:
    - 100 requests/minuto por IP
    - 1000 requests/hora por usuário autenticado
    """
    
    def __init__(self):
        # {key: [(timestamp, count)]}
        self.requests: Dict[str, list] = defaultdict(list)
        self.lock = asyncio.Lock()
        
        # Configuração de limites
        self.limits = {
            "ip_per_minute": 100,
            "ip_per_hour": 1000,
            "user_per_minute": 200,
            "user_per_hour": 5000,
            "consolidar_per_hour": 10,  # Endpoint pesado
        }
    
    async def check_rate_limit(
        self,
        request: Request,
        limit_type: str = "ip_per_minute",
        identifier: Optional[str] = None
    ) -> bool:
        """
        Verifica se request está dentro do limite
        
        Args:
            request: Request do FastAPI
            limit_type: Tipo de limite (ip_per_minute, user_per_hour, etc)
            identifier: Identificador customizado (username, etc)
        
        Returns:
            True se dentro do limite
        
        Raises:
            HTTPException 429 se exceder limite
        """
        # Determina identificador
        if identifier is None:
            identifier = self._get_client_ip(request)
        
        key = f"{limit_type}:{identifier}"
        
        # Determina janela de tempo
        if "minute" in limit_type:
            window = timedelta(minutes=1)
        elif "hour" in limit_type:
            window = timedelta(hours=1)
        else:
            window = timedelta(minutes=1)
        
        limit = self.limits.get(limit_type, 100)
        
        async with self.lock:
            now = datetime.utcnow()
            cutoff = now - window
            
            # Remove requests antigas
            self.requests[key] = [
                (ts, count) for ts, count in self.requests[key]
                if ts > cutoff
            ]
            
            # Conta requests na janela
            total_requests = sum(count for _, count in self.requests[key])
            
            if total_requests >= limit:
                # Calcula tempo até próximo slot disponível
                if self.requests[key]:
                    oldest_ts = self.requests[key][0][0]
                    retry_after = int((oldest_ts + window - now).total_seconds())
                else:
                    retry_after = 60
                
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Rate limit excedido. Limite: {limit} requests por {window}",
                    headers={"Retry-After": str(retry_after)}
                )
            
            # Adiciona request atual
            self.requests[key].append((now, 1))
            
            return True
    
    def _get_client_ip(self, request: Request) -> str:
        """Obtém IP do cliente (considera proxies)"""
        # Verifica headers de proxy
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fallback para IP direto
        if request.client:
            return request.client.host
        
        return "unknown"
    
    async def cleanup_old_entries(self):
        """Remove entradas antigas (executar periodicamente)"""
        async with self.lock:
            now = datetime.utcnow()
            cutoff = now - timedelta(hours=2)  # Mantém últimas 2 horas
            
            keys_to_remove = []
            for key, entries in self.requests.items():
                # Remove entradas antigas
                self.requests[key] = [
                    (ts, count) for ts, count in entries
                    if ts > cutoff
                ]
                
                # Marca chave vazia para remoção
                if not self.requests[key]:
                    keys_to_remove.append(key)
            
            # Remove chaves vazias
            for key in keys_to_remove:
                del self.requests[key]
    
    def get_stats(self) -> Dict:
        """Retorna estatísticas de uso"""
        return {
            "total_keys": len(self.requests),
            "total_requests_tracked": sum(
                sum(count for _, count in entries)
                for entries in self.requests.values()
            ),
            "limits": self.limits
        }


# Instância global
rate_limiter = RateLimiter()


async def rate_limit_dependency(request: Request):
    """Dependency para FastAPI"""
    await rate_limiter.check_rate_limit(request, "ip_per_minute")


async def rate_limit_user(request: Request, username: str):
    """Rate limit por usuário"""
    await rate_limiter.check_rate_limit(
        request,
        "user_per_hour",
        identifier=username
    )


async def rate_limit_endpoint(request: Request, endpoint: str):
    """Rate limit específico por endpoint"""
    limit_type = f"{endpoint}_per_hour"
    if limit_type in rate_limiter.limits:
        await rate_limiter.check_rate_limit(
            request,
            limit_type,
            identifier=f"endpoint:{endpoint}"
        )
