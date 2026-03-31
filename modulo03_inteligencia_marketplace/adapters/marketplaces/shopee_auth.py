"""
Autenticação OAuth Shopee
Gerencia fluxo de autorização e tokens de acesso
"""

import hashlib
import hmac
import time
import urllib.parse
from typing import Optional, Dict, Tuple


class ShopeeAuth:
    """Gerencia autenticação OAuth 2.0 com a Shopee Open Platform"""
    
    def __init__(self, partner_id: str, partner_key: str, redirect_url: str, base_url: str):
        self.partner_id = int(partner_id)
        self.partner_key = partner_key.encode('utf-8')
        self.redirect_url = redirect_url
        self.base_url = base_url.rstrip('/')
    
    def _generate_sign(self, api_path: str, timestamp: int, body: Optional[Dict] = None) -> str:
        """Gera assinatura HMAC-SHA256 para autenticação"""
        # Para endpoints sem body: sign = SHA256(partner_id + api_path + timestamp + partner_key)
        # Para endpoints com body: sign = SHA256(partner_id + api_path + timestamp + body + partner_key)
        
        sign_base = f"{self.partner_id}{api_path}{timestamp}"
        
        if body:
            # Ordena keys do body para consistência
            body_str = ''.join(f"{k}{v}" for k, v in sorted(body.items()))
            sign_base += body_str
        
        sign_base += self.partner_key.decode('utf-8')
        
        return hashlib.sha256(sign_base.encode('utf-8')).hexdigest()
    
    def generate_auth_url(self) -> str:
        """Gera URL para autorização da loja"""
        timestamp = int(time.time())
        api_path = "/api/v2/shop/auth_partner"
        
        # Parâmetros para URL de autorização
        params = {
            'partner_id': self.partner_id,
            'timestamp': timestamp,
            'redirect': self.redirect_url,
        }
        
        # Gera sign para auth URL (formato específico da Shopee)
        sign_base = f"{self.partner_id}{api_path}{timestamp}"
        sign = hashlib.sha256((sign_base + self.partner_key.decode()).encode()).hexdigest()
        params['sign'] = sign
        
        # Constrói URL completa
        query_string = urllib.parse.urlencode(params)
        auth_url = f"{self.base_url}{api_path}?{query_string}"
        
        return auth_url
    
    def get_access_token(self, shop_id: int, code: str) -> Tuple[Optional[str], Optional[str], Optional[int]]:
        """
        Troca código de autorização por access_token
        
        Returns:
            Tuple: (access_token, refresh_token, expires_in) ou (None, None, None) em erro
        """
        import requests
        
        api_path = "/api/v2/auth/token/get"
        timestamp = int(time.time())
        
        body = {
            'code': code,
            'shop_id': shop_id,
            'partner_id': self.partner_id,
        }
        
        sign = self._generate_sign(api_path, timestamp, body)
        
        url = f"{self.base_url}{api_path}"
        headers = {
            'Content-Type': 'application/json',
        }
        params = {
            'partner_id': self.partner_id,
            'timestamp': timestamp,
            'sign': sign,
        }
        
        try:
            response = requests.post(url, headers=headers, params=params, json=body, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if data.get('error'):
                print(f"[ERRO Shopee Auth] {data.get('message', 'Erro desconhecido')}")
                return None, None, None
            
            access_token = data['access_token']
            refresh_token = data.get('refresh_token')
            expires_in = data.get('expire_in', 14400)  # 4 horas padrão
            
            return access_token, refresh_token, expires_in
            
        except requests.exceptions.RequestException as e:
            print(f"[ERRO] Falha na requisição: {e}")
            return None, None, None
    
    def refresh_access_token(self, shop_id: int, refresh_token: str) -> Tuple[Optional[str], Optional[str], Optional[int]]:
        """
        Renova access_token usando refresh_token
        
        Returns:
            Tuple: (new_access_token, new_refresh_token, expires_in) ou (None, None, None)
        """
        import requests
        
        api_path = "/api/v2/auth/access_token/get"
        timestamp = int(time.time())
        
        body = {
            'refresh_token': refresh_token,
            'shop_id': shop_id,
            'partner_id': self.partner_id,
        }
        
        sign = self._generate_sign(api_path, timestamp, body)
        
        url = f"{self.base_url}{api_path}"
        headers = {
            'Content-Type': 'application/json',
        }
        params = {
            'partner_id': self.partner_id,
            'timestamp': timestamp,
            'sign': sign,
        }
        
        try:
            response = requests.post(url, headers=headers, params=params, json=body, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if data.get('error'):
                print(f"[ERRO Refresh Token] {data.get('message', 'Erro desconhecido')}")
                return None, None, None
            
            access_token = data['access_token']
            new_refresh_token = data.get('refresh_token')
            expires_in = data.get('expire_in', 14400)
            
            return access_token, new_refresh_token, expires_in
            
        except requests.exceptions.RequestException as e:
            print(f"[ERRO] Falha ao renovar token: {e}")
            return None, None, None
    
    def validate_callback(self, callback_params: Dict) -> Tuple[bool, Optional[int], Optional[str]]:
        """
        Valida parâmetros retornados no callback de autorização
        
        Args:
            callback_params: Dict com 'code', 'shop_id' (opcional), 'error' (se houver)
        
        Returns:
            Tuple: (sucesso, shop_id, code) ou (False, None, None)
        """
        if 'error' in callback_params:
            print(f"[ERRO Autorização] {callback_params.get('error')}")
            return False, None, None
        
        code = callback_params.get('code')
        shop_id = callback_params.get('shop_id')
        
        if not code:
            print("[ERRO] Código de autorização não recebido")
            return False, None, None
        
        # shop_id pode vir como string, converter para int
        if shop_id:
            shop_id = int(shop_id)
        
        return True, shop_id, code


class TokenManager:
    """Gerencia tokens de acesso com renovação automática"""
    
    def __init__(self, auth: ShopeeAuth, shop_id: int):
        self.auth = auth
        self.shop_id = shop_id
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.expires_at: float = 0
    
    def set_tokens(self, access_token: str, refresh_token: str, expires_in: int):
        """Define tokens após autorização inicial"""
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.expires_at = time.time() + expires_in
    
    def is_token_valid(self) -> bool:
        """Verifica se token atual ainda é válido (com margem de 5 min)"""
        if not self.access_token:
            return False
        return time.time() < (self.expires_at - 300)  # 5 min de margem
    
    def get_valid_token(self) -> Optional[str]:
        """Retorna token válido, renovando se necessário"""
        if self.is_token_valid():
            return self.access_token
        
        if not self.refresh_token:
            print("[ERRO] Não há refresh_token para renovação")
            return None
        
        # Tenta renovar token
        new_token, new_refresh, expires_in = self.auth.refresh_access_token(
            self.shop_id, self.refresh_token
        )
        
        if new_token:
            self.set_tokens(new_token, new_refresh or self.refresh_token, expires_in)
            return new_token
        
        return None
    
    def clear_tokens(self):
        """Limpa tokens (logout)"""
        self.access_token = None
        self.refresh_token = None
        self.expires_at = 0
