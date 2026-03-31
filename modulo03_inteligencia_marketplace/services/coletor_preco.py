"""
Coletor de Preços - Scraper de Concorrentes

Coleta preços de produtos em marketplaces (Shopee, Mercado Livre)
para análise de pricing e oportunidades.
"""

import asyncio
import aiohttp
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json
import re
from urllib.parse import quote

from modulo03_inteligencia_marketplace.core.logger import get_logger
from modulo03_inteligencia_marketplace.core.exceptions import ScraperError

logger = get_logger(__name__)


@dataclass
class PrecoConcorrente:
    """Dados de preço de um concorrente"""
    marketplace: str
    vendedor: str
    preco: float
    preco_original: Optional[float]
    desconto_percentual: Optional[float]
    estoque: Optional[int]
    vendas: Optional[int]
    avaliacao: Optional[float]
    numero_avaliacoes: Optional[int]
    url: str
    sku: Optional[str] = None
    data_coleta: datetime = None
    
    def __post_init__(self):
        if self.data_coleta is None:
            self.data_coleta = datetime.now()


@dataclass
class DadosMercado:
    """Dados agregados de mercado para um produto"""
    titulo: str
    ean: Optional[str]
    preco_minimo: float
    preco_maximo: float
    preco_medio: float
    preco_mediana: float
    numero_concorrentes: int
    precos: List[PrecoConcorrente]
    data_coleta: datetime = None
    
    def __post_init__(self):
        if self.data_coleta is None:
            self.data_coleta = datetime.now()
    
    @property
    def margem_maxima(self) -> float:
        """Margem máxima teórica (comprar no menor, vender no maior)"""
        if self.preco_minimo > 0:
            return ((self.preco_maximo - self.preco_minimo) / self.preco_minimo) * 100
        return 0.0
    
    @property
    def dispersao_preco(self) -> float:
        """Coeficiente de variação dos preços"""
        if self.preco_medio > 0 and len(self.precos) > 1:
            import statistics
            precos = [p.preco for p in self.precos]
            try:
                std = statistics.stdev(precos)
                return (std / self.preco_medio) * 100
            except:
                return 0.0
        return 0.0


class ColetorPrecoMercadoLivre:
    """
    Coletor de preços do Mercado Livre
    
    Usa API pública/search para obter preços.
    """
    
    BASE_URL = "https://api.mercadolibre.com"
    SITE_ID = "MLB"  # Brasil
    
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Obtém ou cria sessão HTTP"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.timeout),
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
            )
        return self._session
    
    async def buscar_produto(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Busca produtos no Mercado Livre
        
        Args:
            query: Termo de busca
            limit: Número máximo de resultados
            
        Returns:
            Lista de produtos encontrados
        """
        session = await self._get_session()
        
        url = f"{self.BASE_URL}/sites/{self.SITE_ID}/search"
        params = {
            "q": query,
            "limit": min(limit, 50)  # Max 50
        }
        
        try:
            async with session.get(url, params=params) as response:
                if response.status != 200:
                    logger.warning(f"ML API retornou {response.status}")
                    return []
                
                data = await response.json()
                return data.get("results", [])
                
        except asyncio.TimeoutError:
            logger.error(f"Timeout ao buscar '{query}' no ML")
            return []
        except Exception as e:
            logger.error(f"Erro ao buscar ML: {e}")
            return []
    
    async def coletar_precos(
        self,
        titulo: str,
        ean: Optional[str] = None,
        max_resultados: int = 10
    ) -> List[PrecoConcorrente]:
        """
        Coleta preços de concorrentes para um produto
        
        Args:
            titulo: Título do produto
            ean: Código EAN (opcional, busca mais precisa)
            max_resultados: Máximo de resultados
            
        Returns:
            Lista de preços de concorrentes
        """
        precos = []
        
        # Busca por EAN se disponível (mais preciso)
        if ean:
            resultados = await self.buscar_produto(ean, limit=max_resultados)
            if len(resultados) >= 3:  # Se achou pelo menos 3 por EAN
                query_usada = f"EAN:{ean}"
            else:
                # Fallback para título
                resultados = await self.buscar_produto(titulo, limit=max_resultados)
                query_usada = titulo
        else:
            resultados = await self.buscar_produto(titulo, limit=max_resultados)
            query_usada = titulo
        
        logger.info(f"ML: {len(resultados)} resultados para '{query_usada[:50]}...'")
        
        for item in resultados:
            try:
                preco = item.get("price", 0)
                if preco <= 0:
                    continue
                
                preco_original = item.get("original_price")
                desconto = None
                if preco_original and preco_original > preco:
                    desconto = ((preco_original - preco) / preco_original) * 100
                
                vendedor = "Desconhecido"
                if "seller" in item and item["seller"]:
                    vendedor = item["seller"].get("nickname", "Desconhecido")
                
                # Verifica se é loja oficial
                tags = item.get("tags", [])
                if "official_store" in tags:
                    vendedor += " (Oficial)"
                
                estoque = item.get("available_quantity")
                vendas = item.get("sold_quantity")
                
                # Dados de avaliação
                avaliacao = None
                num_avaliacoes = None
                if "reviews" in item:
                    avaliacao = item["reviews"].get("rating_average")
                    num_avaliacoes = item["reviews"].get("total")
                
                preco_item = PrecoConcorrente(
                    marketplace="mercado_livre",
                    vendedor=vendedor,
                    preco=preco,
                    preco_original=preco_original,
                    desconto_percentual=round(desconto, 2) if desconto else None,
                    estoque=estoque,
                    vendas=vendas,
                    avaliacao=avaliacao,
                    numero_avaliacoes=num_avaliacoes,
                    url=item.get("permalink", ""),
                    sku=item.get("id")
                )
                
                precos.append(preco_item)
                
            except Exception as e:
                logger.warning(f"Erro ao processar item ML: {e}")
                continue
        
        return precos
    
    async def close(self):
        """Fecha sessão HTTP"""
        if self._session and not self._session.closed:
            await self._session.close()


class ColetorPrecoShopee:
    """
    Coletor de preços da Shopee
    
    Nota: Shopee não tem API pública oficial para preços,
    requer scraping ou API de afiliados.
    """
    
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.timeout)
            )
        return self._session
    
    async def coletar_precos(
        self,
        titulo: str,
        ean: Optional[str] = None,
        max_resultados: int = 10
    ) -> List[PrecoConcorrente]:
        """
        Coleta preços da Shopee
        
        Nota: Implementação básica - em produção usar API oficial
        ou scraping mais robusto.
        """
        # Placeholder - Shopee requer autenticação ou scraping
        logger.warning("Coletor Shopee: implementação básica (requer API key ou scraping)")
        return []
    
    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()


class ColetorPrecoMultiMarketplace:
    """
    Coletor unificado para múltiplos marketplaces
    """
    
    def __init__(self):
        self.coletores = {
            "mercado_livre": ColetorPrecoMercadoLivre(),
            "shopee": ColetorPrecoShopee()
        }
    
    async def coletar_todos(
        self,
        titulo: str,
        ean: Optional[str] = None,
        marketplaces: Optional[List[str]] = None
    ) -> DadosMercado:
        """
        Coleta preços de todos os marketplaces configurados
        
        Args:
            titulo: Título do produto
            ean: Código EAN (opcional)
            marketplaces: Lista de marketplaces (None = todos)
            
        Returns:
            DadosMercado agregados
        """
        if marketplaces is None:
            marketplaces = list(self.coletores.keys())
        
        todas_precos = []
        
        # Coleta em paralelo
        tasks = []
        for mp in marketplaces:
            if mp in self.coletores:
                coletor = self.coletores[mp]
                task = coletor.coletar_precos(titulo, ean)
                tasks.append(task)
        
        resultados = await asyncio.gather(*tasks, return_exceptions=True)
        
        for resultado in resultados:
            if isinstance(resultado, list):
                todas_precos.extend(resultado)
            elif isinstance(resultado, Exception):
                logger.error(f"Erro na coleta: {resultado}")
        
        # Calcula estatísticas
        if todas_precos:
            precos = [p.preco for p in todas_precos]
            preco_min = min(precos)
            preco_max = max(precos)
            preco_medio = sum(precos) / len(precos)
            
            # Mediana
            import statistics
            try:
                preco_mediana = statistics.median(precos)
            except:
                preco_mediana = preco_medio
        else:
            preco_min = preco_max = preco_medio = preco_mediana = 0.0
        
        return DadosMercado(
            titulo=titulo,
            ean=ean,
            preco_minimo=preco_min,
            preco_maximo=preco_max,
            preco_medio=round(preco_medio, 2),
            preco_mediana=round(preco_mediana, 2),
            numero_concorrentes=len(todas_precos),
            precos=todas_precos
        )
    
    async def close(self):
        """Fecha todos os coletores"""
        for coletor in self.coletores.values():
            await coletor.close()


class CachePrecos:
    """
    Cache de preços para evitar coletas repetidas
    """
    
    def __init__(self, ttl_minutos: int = 60):
        self.ttl_minutos = ttl_minutos
        self._cache: Dict[str, tuple] = {}  # key -> (data, timestamp)
    
    def _make_key(self, titulo: str, ean: Optional[str], marketplaces: List[str]) -> str:
        """Cria chave de cache"""
        key_parts = [titulo.lower().strip()[:50]]
        if ean:
            key_parts.append(ean)
        key_parts.extend(sorted(marketplaces))
        return "|".join(key_parts)
    
    def get(self, titulo: str, ean: Optional[str], marketplaces: List[str]) -> Optional[DadosMercado]:
        """Obtém do cache se válido"""
        key = self._make_key(titulo, ean, marketplaces)
        
        if key in self._cache:
            dados, timestamp = self._cache[key]
            idade = (datetime.now() - timestamp).total_seconds() / 60
            
            if idade < self.ttl_minutos:
                logger.debug(f"Cache hit para '{titulo[:30]}...'")
                return dados
            else:
                del self._cache[key]
        
        return None
    
    def set(self, titulo: str, ean: Optional[str], marketplaces: List[str], dados: DadosMercado):
        """Armazena no cache"""
        key = self._make_key(titulo, ean, marketplaces)
        self._cache[key] = (dados, datetime.now())
    
    def clear(self):
        """Limpa cache"""
        self._cache.clear()


# Instância global
coletor_multi = ColetorPrecoMultiMarketplace()
cache_precos = CachePrecos(ttl_minutos=60)


async def coletar_precos_produto(
    titulo: str,
    ean: Optional[str] = None,
    usar_cache: bool = True
) -> DadosMercado:
    """
    Função principal para coletar preços de um produto
    
    Args:
        titulo: Título do produto
        ean: Código EAN (opcional)
        usar_cache: Se True, usa cache de preços
        
    Returns:
        DadosMercado com estatísticas de preço
    """
    marketplaces = ["mercado_livre", "shopee"]
    
    # Verifica cache
    if usar_cache:
        cached = cache_precos.get(titulo, ean, marketplaces)
        if cached:
            return cached
    
    # Coleta
    dados = await coletor_multi.coletar_todos(titulo, ean, marketplaces)
    
    # Armazena cache
    if usar_cache:
        cache_precos.set(titulo, ean, marketplaces, dados)
    
    return dados
