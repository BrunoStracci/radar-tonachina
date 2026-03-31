"""
Validadores de Entrada - Proteção contra ataques

Funcionalidades:
- Validação de caminhos de arquivo (path traversal)
- Sanitização de strings
- Validação de URLs
- Validação de preços e dimensões
"""

from pathlib import Path
from typing import Optional
from fastapi import HTTPException, status
import re
from urllib.parse import urlparse


class InputValidator:
    """Validador de entradas da API"""
    
    @staticmethod
    def validate_file_path(file_path: str, allowed_base_dirs: list = None) -> Path:
        """
        Valida caminho de arquivo contra path traversal
        
        Args:
            file_path: Caminho a validar
            allowed_base_dirs: Lista de diretórios base permitidos
        
        Returns:
            Path validado
        
        Raises:
            HTTPException se caminho inválido
        """
        try:
            path = Path(file_path).resolve()
        except (ValueError, OSError) as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Caminho de arquivo inválido: {str(e)}"
            )
        
        # Verifica caracteres suspeitos
        suspicious_patterns = ['..', '~', '$', '`', '|', ';', '&']
        if any(pattern in str(file_path) for pattern in suspicious_patterns):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Caminho contém caracteres não permitidos"
            )
        
        # Verifica se está dentro dos diretórios permitidos
        if allowed_base_dirs:
            is_allowed = False
            for base_dir in allowed_base_dirs:
                try:
                    base = Path(base_dir).resolve()
                    path.relative_to(base)
                    is_allowed = True
                    break
                except ValueError:
                    continue
            
            if not is_allowed:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Acesso ao diretório não permitido"
                )
        
        # Verifica se arquivo existe
        if not path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Arquivo não encontrado: {file_path}"
            )
        
        # Verifica se é arquivo (não diretório)
        if not path.is_file():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Caminho deve apontar para um arquivo"
            )
        
        # Verifica extensão
        if path.suffix.lower() not in ['.csv', '.json', '.txt']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Tipo de arquivo não permitido: {path.suffix}"
            )
        
        return path
    
    @staticmethod
    def validate_fornecedor(fornecedor: str) -> str:
        """
        Valida nome de fornecedor
        
        Args:
            fornecedor: Nome do fornecedor
        
        Returns:
            Nome validado (lowercase)
        
        Raises:
            HTTPException se inválido
        """
        fornecedor = fornecedor.lower().strip()
        
        # Lista de fornecedores permitidos
        allowed_fornecedores = ['emilar', 'clink', 'zeinimport']
        
        if fornecedor not in allowed_fornecedores:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Fornecedor inválido. Permitidos: {', '.join(allowed_fornecedores)}"
            )
        
        return fornecedor
    
    @staticmethod
    def validate_marketplace(marketplace: str) -> str:
        """Valida nome de marketplace"""
        marketplace = marketplace.lower().strip()
        
        allowed_marketplaces = ['shopee', 'mercado_livre', 'ml']
        
        if marketplace not in allowed_marketplaces:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Marketplace inválido. Permitidos: {', '.join(allowed_marketplaces)}"
            )
        
        # Normaliza
        if marketplace == 'ml':
            marketplace = 'mercado_livre'
        
        return marketplace
    
    @staticmethod
    def validate_price(price: float) -> float:
        """Valida preço"""
        if price < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Preço não pode ser negativo"
            )
        
        if price > 1_000_000:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Preço muito alto (máximo: R$ 1.000.000)"
            )
        
        return round(price, 2)
    
    @staticmethod
    def validate_margin(margin: float) -> float:
        """Valida margem (0-1)"""
        if not 0 <= margin <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Margem deve estar entre 0 e 1 (0% a 100%)"
            )
        
        return margin
    
    @staticmethod
    def validate_query_string(query: str, max_length: int = 500) -> str:
        """Valida string de busca"""
        query = query.strip()
        
        if not query:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Query não pode ser vazia"
            )
        
        if len(query) > max_length:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Query muito longa (máximo: {max_length} caracteres)"
            )
        
        # Remove caracteres de controle
        query = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', query)
        
        return query
    
    @staticmethod
    def validate_url(url: str, allowed_schemes: list = None) -> str:
        """
        Valida URL (proteção contra SSRF)
        
        Args:
            url: URL a validar
            allowed_schemes: Schemes permitidos (default: http, https)
        
        Returns:
            URL validada
        
        Raises:
            HTTPException se URL inválida
        """
        if allowed_schemes is None:
            allowed_schemes = ['http', 'https']
        
        try:
            parsed = urlparse(url)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"URL inválida: {str(e)}"
            )
        
        # Valida scheme
        if parsed.scheme not in allowed_schemes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Scheme não permitido. Permitidos: {', '.join(allowed_schemes)}"
            )
        
        # Bloqueia IPs privados (proteção SSRF)
        hostname = parsed.hostname
        if hostname:
            # Bloqueia localhost
            if hostname in ['localhost', '127.0.0.1', '0.0.0.0', '::1']:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Acesso a localhost não permitido"
                )
            
            # Bloqueia ranges privados
            private_ranges = ['10.', '172.16.', '172.17.', '172.18.', '172.19.',
                            '172.20.', '172.21.', '172.22.', '172.23.', '172.24.',
                            '172.25.', '172.26.', '172.27.', '172.28.', '172.29.',
                            '172.30.', '172.31.', '192.168.']
            
            if any(hostname.startswith(prefix) for prefix in private_ranges):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Acesso a rede privada não permitido"
                )
        
        return url
    
    @staticmethod
    def validate_pagination(limit: int, max_limit: int = 1000) -> int:
        """Valida parâmetro de paginação"""
        if limit < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Limite deve ser maior que 0"
            )
        
        if limit > max_limit:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Limite muito alto (máximo: {max_limit})"
            )
        
        return limit
    
    @staticmethod
    def sanitize_string(text: str, max_length: int = 1000) -> str:
        """Sanitiza string removendo caracteres perigosos"""
        # Remove caracteres de controle
        text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
        
        # Remove tags HTML/XML
        text = re.sub(r'<[^>]+>', '', text)
        
        # Limita tamanho
        if len(text) > max_length:
            text = text[:max_length]
        
        return text.strip()


# Instância global
validator = InputValidator()
