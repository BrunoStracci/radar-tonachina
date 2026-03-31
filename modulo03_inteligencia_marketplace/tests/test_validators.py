"""
Testes dos Validadores de Entrada

Testa proteções contra:
- Path traversal
- SSRF
- Injeção
- Validação de tipos
"""

import pytest
from pathlib import Path
from fastapi import HTTPException

from modulo03_inteligencia_marketplace.api.validators import InputValidator, validator


class TestInputValidator:
    """Testes da classe InputValidator"""
    
    def test_validate_file_path_valid(self, tmp_path):
        """Testa validação de caminho válido"""
        # Cria arquivo de teste
        test_file = tmp_path / "test.csv"
        test_file.write_text("test")
        
        # Valida
        result = validator.validate_file_path(
            str(test_file),
            allowed_base_dirs=[str(tmp_path)]
        )
        
        assert result == test_file.resolve()
    
    def test_validate_file_path_traversal(self, tmp_path):
        """Testa proteção contra path traversal"""
        malicious_paths = [
            "../../../etc/passwd",
            "..\\..\\..\\windows\\system32",
            "~/sensitive_file",
            "test/../../../etc/passwd"
        ]
        
        for path in malicious_paths:
            with pytest.raises(HTTPException) as exc_info:
                validator.validate_file_path(path, [str(tmp_path)])
            
            assert exc_info.value.status_code == 400
            assert "caracteres não permitidos" in exc_info.value.detail.lower()
    
    def test_validate_file_path_outside_allowed_dirs(self, tmp_path):
        """Testa rejeição de arquivo fora dos diretórios permitidos"""
        other_dir = tmp_path / "other"
        other_dir.mkdir()
        test_file = other_dir / "test.csv"
        test_file.write_text("test")
        
        allowed_dir = tmp_path / "allowed"
        allowed_dir.mkdir()
        
        with pytest.raises(HTTPException) as exc_info:
            validator.validate_file_path(
                str(test_file),
                allowed_base_dirs=[str(allowed_dir)]
            )
        
        assert exc_info.value.status_code == 403
        assert "não permitido" in exc_info.value.detail.lower()
    
    def test_validate_file_path_not_exists(self, tmp_path):
        """Testa rejeição de arquivo inexistente"""
        with pytest.raises(HTTPException) as exc_info:
            validator.validate_file_path(
                str(tmp_path / "nonexistent.csv"),
                [str(tmp_path)]
            )
        
        assert exc_info.value.status_code == 404
    
    def test_validate_file_path_invalid_extension(self, tmp_path):
        """Testa rejeição de extensão não permitida"""
        test_file = tmp_path / "test.exe"
        test_file.write_text("test")
        
        with pytest.raises(HTTPException) as exc_info:
            validator.validate_file_path(str(test_file), [str(tmp_path)])
        
        assert exc_info.value.status_code == 400
        assert "tipo de arquivo não permitido" in exc_info.value.detail.lower()
    
    def test_validate_fornecedor_valid(self):
        """Testa validação de fornecedor válido"""
        valid_fornecedores = ["emilar", "clink", "zeinimport", "EMILAR", "Clink"]
        
        for fornecedor in valid_fornecedores:
            result = validator.validate_fornecedor(fornecedor)
            assert result in ["emilar", "clink", "zeinimport"]
    
    def test_validate_fornecedor_invalid(self):
        """Testa rejeição de fornecedor inválido"""
        with pytest.raises(HTTPException) as exc_info:
            validator.validate_fornecedor("hacker")
        
        assert exc_info.value.status_code == 400
        assert "fornecedor inválido" in exc_info.value.detail.lower()
    
    def test_validate_marketplace_valid(self):
        """Testa validação de marketplace válido"""
        assert validator.validate_marketplace("shopee") == "shopee"
        assert validator.validate_marketplace("mercado_livre") == "mercado_livre"
        assert validator.validate_marketplace("ml") == "mercado_livre"
    
    def test_validate_marketplace_invalid(self):
        """Testa rejeição de marketplace inválido"""
        with pytest.raises(HTTPException):
            validator.validate_marketplace("amazon")
    
    def test_validate_price_valid(self):
        """Testa validação de preço válido"""
        assert validator.validate_price(100.50) == 100.50
        assert validator.validate_price(0.01) == 0.01
        assert validator.validate_price(999999.99) == 999999.99
    
    def test_validate_price_negative(self):
        """Testa rejeição de preço negativo"""
        with pytest.raises(HTTPException) as exc_info:
            validator.validate_price(-10.00)
        
        assert exc_info.value.status_code == 400
        assert "negativo" in exc_info.value.detail.lower()
    
    def test_validate_price_too_high(self):
        """Testa rejeição de preço muito alto"""
        with pytest.raises(HTTPException) as exc_info:
            validator.validate_price(2_000_000.00)
        
        assert exc_info.value.status_code == 400
    
    def test_validate_margin_valid(self):
        """Testa validação de margem válida"""
        assert validator.validate_margin(0.0) == 0.0
        assert validator.validate_margin(0.5) == 0.5
        assert validator.validate_margin(1.0) == 1.0
    
    def test_validate_margin_invalid(self):
        """Testa rejeição de margem inválida"""
        with pytest.raises(HTTPException):
            validator.validate_margin(-0.1)
        
        with pytest.raises(HTTPException):
            validator.validate_margin(1.5)
    
    def test_validate_query_string_valid(self):
        """Testa validação de query válida"""
        result = validator.validate_query_string("produto teste")
        assert result == "produto teste"
    
    def test_validate_query_string_empty(self):
        """Testa rejeição de query vazia"""
        with pytest.raises(HTTPException):
            validator.validate_query_string("")
        
        with pytest.raises(HTTPException):
            validator.validate_query_string("   ")
    
    def test_validate_query_string_too_long(self):
        """Testa rejeição de query muito longa"""
        long_query = "a" * 1000
        with pytest.raises(HTTPException):
            validator.validate_query_string(long_query, max_length=500)
    
    def test_validate_url_valid(self):
        """Testa validação de URL válida"""
        valid_urls = [
            "https://example.com/image.jpg",
            "http://cdn.shopee.com/product.png",
            "https://api.mercadolivre.com/items/123"
        ]
        
        for url in valid_urls:
            result = validator.validate_url(url)
            assert result == url
    
    def test_validate_url_ssrf_localhost(self):
        """Testa proteção contra SSRF - localhost"""
        malicious_urls = [
            "http://localhost/admin",
            "http://127.0.0.1/secret",
            "http://0.0.0.0/internal",
            "http://[::1]/admin"
        ]
        
        for url in malicious_urls:
            with pytest.raises(HTTPException) as exc_info:
                validator.validate_url(url)
            
            assert exc_info.value.status_code == 403
            assert "localhost" in exc_info.value.detail.lower()
    
    def test_validate_url_ssrf_private_network(self):
        """Testa proteção contra SSRF - redes privadas"""
        malicious_urls = [
            "http://10.0.0.1/admin",
            "http://172.16.0.1/internal",
            "http://192.168.1.1/router"
        ]
        
        for url in malicious_urls:
            with pytest.raises(HTTPException) as exc_info:
                validator.validate_url(url)
            
            assert exc_info.value.status_code == 403
            assert "privada" in exc_info.value.detail.lower()
    
    def test_validate_url_invalid_scheme(self):
        """Testa rejeição de scheme inválido"""
        with pytest.raises(HTTPException):
            validator.validate_url("file:///etc/passwd")
        
        with pytest.raises(HTTPException):
            validator.validate_url("ftp://example.com/file")
    
    def test_validate_pagination_valid(self):
        """Testa validação de paginação válida"""
        assert validator.validate_pagination(10) == 10
        assert validator.validate_pagination(100) == 100
        assert validator.validate_pagination(1000) == 1000
    
    def test_validate_pagination_invalid(self):
        """Testa rejeição de paginação inválida"""
        with pytest.raises(HTTPException):
            validator.validate_pagination(0)
        
        with pytest.raises(HTTPException):
            validator.validate_pagination(-10)
        
        with pytest.raises(HTTPException):
            validator.validate_pagination(2000, max_limit=1000)
    
    def test_sanitize_string(self):
        """Testa sanitização de strings"""
        # Remove caracteres de controle
        assert validator.sanitize_string("test\x00\x01") == "test"
        
        # Remove tags HTML
        assert validator.sanitize_string("<script>alert('xss')</script>") == "alert('xss')"
        
        # Limita tamanho
        long_text = "a" * 2000
        result = validator.sanitize_string(long_text, max_length=1000)
        assert len(result) == 1000
