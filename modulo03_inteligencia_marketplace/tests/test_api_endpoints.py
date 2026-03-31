"""
Testes dos Endpoints da API

Testa:
- Health check
- Login
- Endpoints protegidos
- Validação de entrada
- Respostas de erro
"""

import pytest
from fastapi import status


@pytest.mark.api
class TestPublicEndpoints:
    """Testes de endpoints públicos"""
    
    def test_root_endpoint(self, api_client):
        """Testa endpoint raiz"""
        response = api_client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "nome" in data
        assert "versao" in data
        assert "status" in data
        assert data["status"] == "online"
    
    def test_health_check(self, api_client):
        """Testa health check"""
        response = api_client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "componentes" in data
    
    def test_docs_endpoint(self, api_client):
        """Testa endpoint de documentação"""
        response = api_client.get("/docs")
        
        # Deve retornar HTML da documentação
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]


@pytest.mark.api
class TestAuthEndpoints:
    """Testes de endpoints de autenticação"""
    
    def test_login_success(self, api_client):
        """Testa login bem-sucedido"""
        response = api_client.post(
            "/auth/login",
            params={"username": "admin", "password": "admin123"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        
        # Tokens não devem estar vazios
        assert len(data["access_token"]) > 20
        assert len(data["refresh_token"]) > 20
    
    def test_login_wrong_password(self, api_client):
        """Testa login com senha errada"""
        response = api_client.post(
            "/auth/login",
            params={"username": "admin", "password": "wrong"}
        )
        
        assert response.status_code == 401
        assert "credenciais" in response.json()["detail"].lower()
    
    def test_login_nonexistent_user(self, api_client):
        """Testa login com usuário inexistente"""
        response = api_client.post(
            "/auth/login",
            params={"username": "hacker", "password": "password"}
        )
        
        assert response.status_code == 401
    
    def test_login_missing_parameters(self, api_client):
        """Testa login sem parâmetros"""
        response = api_client.post("/auth/login")
        
        assert response.status_code == 422  # Validation error


@pytest.mark.api
class TestProtectedEndpoints:
    """Testes de endpoints protegidos"""
    
    def test_access_without_token(self, api_client):
        """Testa acesso sem token"""
        endpoints = [
            "/produtos",
            "/consolidar",
            "/buscar"
        ]
        
        for endpoint in endpoints:
            response = api_client.get(endpoint)
            # Deve retornar 401 ou 403
            assert response.status_code in [401, 403, 422]
    
    def test_access_with_invalid_token(self, api_client):
        """Testa acesso com token inválido"""
        headers = {"Authorization": "Bearer invalid_token"}
        
        response = api_client.get("/produtos", headers=headers)
        assert response.status_code == 401
    
    def test_access_with_valid_token(self, api_client, auth_headers):
        """Testa acesso com token válido"""
        response = api_client.get("/health", headers=auth_headers)
        
        # Health check não requer auth, mas deve aceitar token
        assert response.status_code == 200


@pytest.mark.api
class TestValidationEndpoints:
    """Testes de validação de entrada"""
    
    def test_consolidar_invalid_fornecedor(self, api_client, auth_headers):
        """Testa consolidação com fornecedor inválido"""
        payload = {
            "arquivos": [
                {
                    "caminho": "/tmp/test.csv",
                    "fornecedor": "fornecedor_invalido"
                }
            ]
        }
        
        response = api_client.post(
            "/consolidar",
            json=payload,
            headers=auth_headers
        )
        
        # Deve retornar erro de validação
        assert response.status_code in [400, 422]
    
    def test_consolidar_path_traversal(self, api_client, auth_headers):
        """Testa proteção contra path traversal"""
        payload = {
            "arquivos": [
                {
                    "caminho": "../../../etc/passwd",
                    "fornecedor": "emilar"
                }
            ]
        }
        
        response = api_client.post(
            "/consolidar",
            json=payload,
            headers=auth_headers
        )
        
        # Deve bloquear
        assert response.status_code in [400, 403]
    
    def test_buscar_empty_query(self, api_client, auth_headers):
        """Testa busca com query vazia"""
        payload = {
            "query": "",
            "n_resultados": 10
        }
        
        response = api_client.post(
            "/buscar",
            json=payload,
            headers=auth_headers
        )
        
        # Deve retornar erro de validação
        assert response.status_code in [400, 422]
    
    def test_buscar_query_too_long(self, api_client, auth_headers):
        """Testa busca com query muito longa"""
        payload = {
            "query": "a" * 1000,
            "n_resultados": 10
        }
        
        response = api_client.post(
            "/buscar",
            json=payload,
            headers=auth_headers
        )
        
        # Deve retornar erro de validação
        assert response.status_code in [400, 422]
    
    def test_matching_invalid_marketplace(self, api_client, auth_headers):
        """Testa matching com marketplace inválido"""
        payload = {
            "titulo_produto": "Produto Teste",
            "preco_marketplace": 100.0,
            "marketplace": "amazon",  # Não suportado
            "margem_minima": 0.3
        }
        
        response = api_client.post(
            "/matching",
            json=payload,
            headers=auth_headers
        )
        
        # Deve retornar erro de validação
        assert response.status_code in [400, 422]
    
    def test_matching_negative_price(self, api_client, auth_headers):
        """Testa matching com preço negativo"""
        payload = {
            "titulo_produto": "Produto Teste",
            "preco_marketplace": -100.0,  # Negativo
            "marketplace": "shopee",
            "margem_minima": 0.3
        }
        
        response = api_client.post(
            "/matching",
            json=payload,
            headers=auth_headers
        )
        
        # Deve retornar erro de validação
        assert response.status_code in [400, 422]


@pytest.mark.api
class TestErrorHandling:
    """Testes de tratamento de erros"""
    
    def test_404_not_found(self, api_client):
        """Testa endpoint inexistente"""
        response = api_client.get("/endpoint_inexistente")
        
        assert response.status_code == 404
    
    def test_405_method_not_allowed(self, api_client):
        """Testa método HTTP não permitido"""
        # Health check é GET, tenta POST
        response = api_client.post("/health")
        
        assert response.status_code == 405
    
    def test_422_validation_error(self, api_client):
        """Testa erro de validação Pydantic"""
        # Login sem parâmetros obrigatórios
        response = api_client.post("/auth/login")
        
        assert response.status_code == 422
        data = response.json()
        
        assert "detail" in data
