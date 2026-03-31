"""
Cliente API Shopee Open Platform
Implementa autenticação e endpoints principais da API v2
"""

import requests
import hashlib
import hmac
import time
import json
from typing import List, Dict, Optional
from datetime import datetime


class ShopeeAPIClient:
    """
    Cliente para Shopee Open Platform API v2
    
    Documentação: https://open.shopee.com/documents
    
    Funcionalidades:
    - Autenticação via HMAC-SHA256
    - Listagem de produtos
    - Detalhes de produtos
    - Atualização de preços
    - Criação de produtos
    """
    
    BASE_URL = "https://partner.shopeemobile.com"
    API_VERSION = "v2"
    
    def __init__(self, partner_id: int, partner_key: str, shop_id: int, access_token: Optional[str] = None):
        """
        Inicializa cliente API Shopee
        
        Args:
            partner_id: ID do parceiro (fornecido pela Shopee)
            partner_key: Chave secreta do parceiro
            shop_id: ID da loja
            access_token: Token de acesso (opcional, para operações autenticadas)
        """
        self.partner_id = partner_id
        self.partner_key = partner_key
        self.shop_id = shop_id
        self.access_token = access_token
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "User-Agent": "TonaChinaArbitrage/1.0"
        })
    
    def _generate_signature(self, path: str, timestamp: int, access_token: str = "", shop_id: int = 0) -> str:
        """
        Gera assinatura HMAC-SHA256 para autenticação
        
        Formato: HMAC-SHA256(partner_id + path + timestamp + access_token + shop_id, partner_key)
        
        Args:
            path: Caminho da API (ex: /api/v2/product/get_item_list)
            timestamp: Unix timestamp
            access_token: Token de acesso (vazio para auth inicial)
            shop_id: ID da loja (0 para auth inicial)
        
        Returns:
            Assinatura hexadecimal
        """
        base_string = f"{self.partner_id}{path}{timestamp}{access_token}{shop_id}"
        
        signature = hmac.new(
            self.partner_key.encode('utf-8'),
            base_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return signature
    
    def _make_request(
        self, 
        endpoint: str, 
        method: str = "GET",
        params: Optional[Dict] = None,
        body: Optional[Dict] = None,
        require_auth: bool = True
    ) -> Dict:
        """
        Faz requisição autenticada à API Shopee
        
        Args:
            endpoint: Endpoint da API (ex: /product/get_item_list)
            method: Método HTTP (GET, POST, PUT)
            params: Parâmetros de query string
            body: Corpo da requisição (para POST/PUT)
            require_auth: Se requer access_token
        
        Returns:
            Resposta JSON da API
        
        Raises:
            requests.HTTPError: Se requisição falhar
            ValueError: Se require_auth=True mas access_token não configurado
        """
        timestamp = int(time.time())
        path = f"/api/{self.API_VERSION}{endpoint}"
        
        # Prepara parâmetros comuns
        common_params = {
            "partner_id": self.partner_id,
            "timestamp": timestamp,
            "shop_id": self.shop_id
        }
        
        # Adiciona access_token se necessário
        access_token_for_sign = ""
        if require_auth:
            if not self.access_token:
                raise ValueError("access_token é necessário para este endpoint")
            common_params["access_token"] = self.access_token
            access_token_for_sign = self.access_token
        
        # Gera assinatura
        sign = self._generate_signature(path, timestamp, access_token_for_sign, self.shop_id)
        common_params["sign"] = sign
        
        # Mescla com parâmetros customizados
        if params:
            common_params.update(params)
        
        # Monta URL
        url = f"{self.BASE_URL}{path}"
        
        # Faz requisição
        try:
            if method == "GET":
                response = self.session.get(url, params=common_params, timeout=30)
            elif method == "POST":
                response = self.session.post(url, params=common_params, json=body, timeout=30)
            elif method == "PUT":
                response = self.session.put(url, params=common_params, json=body, timeout=30)
            else:
                raise ValueError(f"Método HTTP não suportado: {method}")
            
            response.raise_for_status()
            return response.json()
        
        except requests.exceptions.RequestException as e:
            print(f"❌ Erro na requisição Shopee: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"   Resposta: {e.response.text}")
            raise
    
    # ========== ENDPOINTS DE PRODUTO ==========
    
    def get_item_list(self, offset: int = 0, page_size: int = 100, item_status: str = "NORMAL") -> Dict:
        """
        Lista produtos da loja
        
        Args:
            offset: Posição inicial (paginação)
            page_size: Itens por página (max 100)
            item_status: Status do produto (NORMAL, DELETED, BANNED, UNLIST)
        
        Returns:
            Dict com 'item' (lista de item_id) e 'total_count'
        """
        params = {
            "offset": offset,
            "page_size": page_size,
            "item_status": item_status
        }
        
        result = self._make_request("/product/get_item_list", params=params)
        return result.get("response", {})
    
    def get_item_base_info(self, item_id_list: List[int]) -> List[Dict]:
        """
        Obtém informações básicas de produtos (até 50 por vez)
        
        Args:
            item_id_list: Lista de IDs de produtos (max 50)
        
        Returns:
            Lista de dicionários com informações dos produtos
        """
        if len(item_id_list) > 50:
            raise ValueError("Máximo de 50 item_ids por requisição")
        
        params = {
            "item_id_list": ",".join(map(str, item_id_list)),
            "need_tax_info": False,
            "need_complaint_policy": False
        }
        
        result = self._make_request("/product/get_item_base_info", params=params)
        return result.get("response", {}).get("item_list", [])
    
    def update_price(self, item_id: int, price_list: List[Dict]) -> Dict:
        """
        Atualiza preço de um produto
        
        Args:
            item_id: ID do produto
            price_list: Lista de preços por variação
                Exemplo: [{"model_id": 0, "original_price": 99.90}]
        
        Returns:
            Resposta da API
        """
        body = {
            "item_id": item_id,
            "price_list": price_list
        }
        
        result = self._make_request("/product/update_price", method="POST", body=body)
        return result.get("response", {})
    
    def update_stock(self, item_id: int, stock_list: List[Dict]) -> Dict:
        """
        Atualiza estoque de um produto
        
        Args:
            item_id: ID do produto
            stock_list: Lista de estoque por variação
                Exemplo: [{"model_id": 0, "normal_stock": 100}]
        
        Returns:
            Resposta da API
        """
        body = {
            "item_id": item_id,
            "stock_list": stock_list
        }
        
        result = self._make_request("/product/update_stock", method="POST", body=body)
        return result.get("response", {})
    
    def add_item(self, item_data: Dict) -> Dict:
        """
        Cria novo produto na loja
        
        Args:
            item_data: Dados completos do produto
                Campos obrigatórios:
                - original_price (float)
                - description (str)
                - item_name (str)
                - category_id (int)
                - image (dict com image_id_list)
                - dimension (dict com package_length, package_width, package_height)
                - weight (float em kg)
                - item_status (str: NORMAL ou UNLIST)
        
        Returns:
            Dict com item_id do produto criado
        """
        result = self._make_request("/product/add_item", method="POST", body=item_data)
        return result.get("response", {})
    
    def delete_item(self, item_id: int) -> Dict:
        """
        Deleta produto da loja
        
        Args:
            item_id: ID do produto
        
        Returns:
            Resposta da API
        """
        body = {"item_id": item_id}
        result = self._make_request("/product/delete_item", method="POST", body=body)
        return result.get("response", {})
    
    def unlist_item(self, item_id: int, unlist: bool = True) -> Dict:
        """
        Remove produto da listagem (sem deletar)
        
        Args:
            item_id: ID do produto
            unlist: True para remover, False para reativar
        
        Returns:
            Resposta da API
        """
        body = {
            "item_id": item_id,
            "unlist": unlist
        }
        result = self._make_request("/product/unlist_item", method="POST", body=body)
        return result.get("response", {})
    
    # ========== ENDPOINTS DE LOJA ==========
    
    def get_shop_info(self) -> Dict:
        """
        Obtém informações da loja
        
        Returns:
            Dict com informações da loja (nome, status, etc)
        """
        result = self._make_request("/shop/get_shop_info")
        return result.get("response", {})
    
    # ========== UTILITÁRIOS ==========
    
    def listar_todos_produtos(self, item_status: str = "NORMAL") -> List[int]:
        """
        Lista todos os produtos da loja (com paginação automática)
        
        Args:
            item_status: Status dos produtos a listar
        
        Returns:
            Lista completa de item_ids
        """
        all_items = []
        offset = 0
        page_size = 100
        
        while True:
            response = self.get_item_list(offset=offset, page_size=page_size, item_status=item_status)
            items = response.get("item", [])
            
            if not items:
                break
            
            # Extrai apenas os item_ids
            item_ids = [item["item_id"] for item in items]
            all_items.extend(item_ids)
            
            # Verifica se há mais páginas
            total_count = response.get("total_count", 0)
            if offset + page_size >= total_count:
                break
            
            offset += page_size
        
        return all_items
    
    def obter_detalhes_completos(self, item_ids: List[int]) -> List[Dict]:
        """
        Obtém detalhes completos de múltiplos produtos (com chunking automático)
        
        Args:
            item_ids: Lista de IDs de produtos
        
        Returns:
            Lista completa de produtos com detalhes
        """
        all_details = []
        
        # Processa em chunks de 50 (limite da API)
        for i in range(0, len(item_ids), 50):
            chunk = item_ids[i:i+50]
            details = self.get_item_base_info(chunk)
            all_details.extend(details)
            
            # Rate limiting: aguarda 0.1s entre requisições
            if i + 50 < len(item_ids):
                time.sleep(0.1)
        
        return all_details
    
    def testar_conexao(self) -> bool:
        """
        Testa conexão com a API
        
        Returns:
            True se conexão OK, False caso contrário
        """
        try:
            info = self.get_shop_info()
            if info:
                print(f"✅ Conectado à loja: {info.get('shop_name', 'N/A')}")
                return True
        except Exception as e:
            print(f"❌ Erro ao conectar: {e}")
            return False
        
        return False
