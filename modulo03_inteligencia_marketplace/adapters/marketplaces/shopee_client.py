"""
Cliente HTTP para API Shopee
Realiza chamadas autenticadas aos endpoints da Shopee Open Platform
"""

import hashlib
import hmac
import time
from typing import Optional, Dict, List, Any
import requests

from modulo03_inteligencia_marketplace.adapters.marketplaces.shopee_auth import TokenManager


class ShopeeAPIClient:
    """Cliente para chamadas à API Shopee"""
    
    def __init__(self, partner_id: str, partner_key: str, shop_id: str, token_manager: TokenManager, base_url: str):
        self.partner_id = int(partner_id)
        self.partner_key = partner_key.encode('utf-8')
        self.shop_id = int(shop_id)
        self.token_manager = token_manager
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
    
    def _generate_sign(self, api_path: str, timestamp: int, access_token: str = "") -> str:
        """
        Gera assinatura HMAC-SHA256 conforme Shopee Open Platform v2.
        Formato: HMAC-SHA256(partner_id + path + timestamp + access_token + shop_id, partner_key)
        """
        base_string = f"{self.partner_id}{api_path}{timestamp}{access_token}{self.shop_id}"
        return hmac.new(
            self.partner_key,
            base_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
    
    def _make_request(
        self, 
        method: str, 
        api_path: str, 
        body: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Optional[Dict]:
        """Faz requisição autenticada à API"""
        
        # Obtém token válido (renova se necessário)
        access_token = self.token_manager.get_valid_token()
        if not access_token:
            print("[ERRO] Não foi possível obter token válido")
            return None
        
        timestamp = int(time.time())
        sign = self._generate_sign(api_path, timestamp, access_token)
        
        # Parâmetros de autenticação
        auth_params = {
            'partner_id': self.partner_id,
            'timestamp': timestamp,
            'sign': sign,
            'access_token': access_token,
            'shop_id': self.shop_id,
        }
        
        # Merge com params adicionais
        if params:
            auth_params.update(params)
        
        url = f"{self.base_url}{api_path}"
        headers = {
            'Content-Type': 'application/json',
        }
        
        try:
            if method.upper() == 'GET':
                response = self.session.get(url, headers=headers, params=auth_params, timeout=30)
            else:
                response = self.session.post(url, headers=headers, params=auth_params, json=body or {}, timeout=30)
            
            response.raise_for_status()
            data = response.json()
            
            # Verifica erro da API Shopee
            if data.get('error'):
                error_code = data.get('error')
                error_msg = data.get('message', 'Erro desconhecido')
                print(f"[ERRO API Shopee] Código {error_code}: {error_msg}")
                return None
            
            return data.get('response', data)  # Retorna dados da response ou data completo
            
        except requests.exceptions.Timeout:
            print("[ERRO] Timeout na requisição")
            return None
        except requests.exceptions.RequestException as e:
            print(f"[ERRO] Falha na requisição: {e}")
            return None
    
    # ============ ENDPOINTS DE PRODUTOS ============
    
    def get_product_list(
        self, 
        offset: int = 0, 
        page_size: int = 100,
        item_status: str = "NORMAL"
    ) -> Optional[Dict]:
        """
        Obtém lista de produtos da loja
        
        Args:
            offset: Paginação (início)
            page_size: Itens por página (máx 100)
            item_status: "NORMAL", "BANNED", "DELETED", "UNLIST"
        
        Returns:
            Dict com 'item' (lista de produtos) e 'total_count'
        """
        api_path = "/api/v2/product/get_item_list"
        body = {
            'offset': offset,
            'page_size': page_size,
            'item_status': item_status,
        }
        
        return self._make_request('POST', api_path, body=body)
    
    def get_product_detail(self, item_id_list: List[int]) -> Optional[Dict]:
        """
        Obtém detalhes de produtos específicos
        
        Args:
            item_id_list: Lista de IDs de produtos (máx 50)
        
        Returns:
            Dict com detalhes dos produtos
        """
        api_path = "/api/v2/product/get_item_base_info"
        
        # Shopee espera item_id_list como lista no body
        body = {
            'item_id_list': item_id_list[:50]  # Limite de 50 por chamada
        }
        
        return self._make_request('POST', api_path, body=body)
    
    def search_products(
        self, 
        keyword: str, 
        offset: int = 0, 
        page_size: int = 100
    ) -> Optional[Dict]:
        """
        Busca produtos na loja por palavra-chave
        
        Args:
            keyword: Termo de busca
            offset: Paginação
            page_size: Itens por página
        
        Returns:
            Dict com resultados da busca
        """
        api_path = "/api/v2/product/search_item"
        body = {
            'keyword': keyword,
            'offset': offset,
            'page_size': page_size,
        }
        
        return self._make_request('POST', api_path, body=body)
    
    def get_all_products(self, item_status: str = "NORMAL") -> List[Dict]:
        """
        Obtém TODOS os produtos da loja (paginação automática)
        
        Args:
            item_status: Status dos itens
        
        Returns:
            Lista completa de produtos
        """
        all_products = []
        offset = 0
        page_size = 100
        
        while True:
            result = self.get_product_list(offset=offset, page_size=page_size, item_status=item_status)
            
            if not result:
                break
            
            items = result.get('item', [])
            if not items:
                break
            
            all_products.extend(items)
            
            # Verifica se há mais páginas
            total = result.get('total_count', 0)
            if offset + page_size >= total:
                break
            
            offset += page_size
        
        return all_products
    
    # ============ ENDPOINTS DE PEDIDOS ============
    
    def get_order_list(
        self, 
        time_range_field: str = "create_time",
        time_from: int = None,
        time_to: int = None,
        page_size: int = 100,
        cursor: str = ""
    ) -> Optional[Dict]:
        """
        Obtém lista de pedidos
        
        Args:
            time_range_field: "create_time" ou "update_time"
            time_from: Timestamp início
            time_to: Timestamp fim
            page_size: Itens por página
            cursor: Paginação (próxima página)
        
        Returns:
            Dict com lista de pedidos
        """
        api_path = "/api/v2/order/get_order_list"
        
        # Define período padrão (últimos 30 dias) se não especificado
        if time_to is None:
            time_to = int(time.time())
        if time_from is None:
            time_from = time_to - (30 * 24 * 60 * 60)  # 30 dias
        
        body = {
            'time_range_field': time_range_field,
            'time_from': time_from,
            'time_to': time_to,
            'page_size': page_size,
        }
        
        if cursor:
            body['cursor'] = cursor
        
        return self._make_request('POST', api_path, body=body)
    
    def get_order_detail(self, order_sn_list: List[str]) -> Optional[Dict]:
        """
        Obtém detalhes de pedidos específicos
        
        Args:
            order_sn_list: Lista de números de pedido (máx 50)
        
        Returns:
            Dict com detalhes dos pedidos
        """
        api_path = "/api/v2/order/get_order_detail"
        body = {
            'order_sn_list': order_sn_list[:50]
        }
        
        return self._make_request('POST', api_path, body=body)
    
    # ============ ENDPOINTS DE LOJA ============
    
    def get_shop_info(self) -> Optional[Dict]:
        """
        Obtém informações da loja
        
        Returns:
            Dict com dados da loja (nome, status, etc.)
        """
        api_path = "/api/v2/shop/get_shop_info"
        return self._make_request('GET', api_path)
    
    def get_shipping_parameter(self, order_sn: str) -> Optional[Dict]:
        """
        Obtém parâmetros de envio para um pedido
        
        Args:
            order_sn: Número do pedido
        
        Returns:
            Dict com opções de envio
        """
        api_path = "/api/v2/logistics/get_shipping_parameter"
        body = {
            'order_sn': order_sn
        }
        
        return self._make_request('POST', api_path, body=body)
    
    # ============ UTILIDADES ============
    
    def get_product_prices(self, item_ids: List[int]) -> Dict[int, float]:
        """
        Obtém preços atuais de produtos específicos
        
        Args:
            item_ids: Lista de IDs de produtos
        
        Returns:
            Dict mapeando item_id -> preço
        """
        prices = {}
        
        # Processa em lotes de 50 (limite da API)
        for i in range(0, len(item_ids), 50):
            batch = item_ids[i:i+50]
            detail = self.get_product_detail(batch)
            
            if detail and 'item_list' in detail:
                for item in detail['item_list']:
                    item_id = item.get('item_id')
                    price_info = item.get('price_info', [])
                    if price_info:
                        # Preço atual é o primeiro da lista
                        prices[item_id] = float(price_info[0].get('original_price', 0))
        
        return prices
    
    def search_and_compare(
        self, 
        keyword: str, 
        min_price: Optional[float] = None,
        max_price: Optional[float] = None
    ) -> List[Dict]:
        """
        Busca produtos e filtra por faixa de preço
        
        Args:
            keyword: Termo de busca
            min_price: Preço mínimo (opcional)
            max_price: Preço máximo (opcional)
        
        Returns:
            Lista de produtos filtrados
        """
        results = []
        offset = 0
        page_size = 100
        
        while True:
            search_result = self.search_products(keyword, offset=offset, page_size=page_size)
            
            if not search_result:
                break
            
            items = search_result.get('item', [])
            if not items:
                break
            
            for item in items:
                price = float(item.get('price', 0))
                
                # Aplica filtros de preço
                if min_price is not None and price < min_price:
                    continue
                if max_price is not None and price > max_price:
                    continue
                
                results.append(item)
            
            # Verifica se há mais resultados
            if len(items) < page_size:
                break
            
            offset += page_size
            
            # Limite de segurança
            if offset > 1000:
                break
        
        return results
