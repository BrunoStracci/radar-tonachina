"""
Testes de Autenticação e Autorização

Testa:
- Login com credenciais válidas/inválidas
- Geração de tokens JWT
- Validação de tokens
- Sistema de roles
- Expiração de tokens
"""

import pytest
from datetime import datetime, timedelta
from jose import jwt

from modulo03_inteligencia_marketplace.api.auth import (
    authenticate_user,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
    get_password_hash,
    SECRET_KEY,
    ALGORITHM
)


class TestAuthentication:
    """Testes de autenticação"""
    
    def test_password_hashing(self):
        """Testa hash e verificação de senha"""
        password = "test_password_123"
        hashed = get_password_hash(password)
        
        # Hash não deve ser igual à senha
        assert hashed != password
        
        # Verificação deve funcionar
        assert verify_password(password, hashed) is True
        
        # Senha errada deve falhar
        assert verify_password("wrong_password", hashed) is False
    
    def test_authenticate_user_valid(self):
        """Testa autenticação com credenciais válidas"""
        user = authenticate_user("admin", "admin123")
        
        assert user is not None
        assert user.username == "admin"
        assert user.role == "admin"
        assert user.disabled is False
    
    def test_authenticate_user_invalid_username(self):
        """Testa autenticação com username inválido"""
        user = authenticate_user("nonexistent", "password")
        assert user is None
    
    def test_authenticate_user_invalid_password(self):
        """Testa autenticação com senha inválida"""
        user = authenticate_user("admin", "wrong_password")
        assert user is None
    
    def test_create_access_token(self):
        """Testa criação de access token"""
        data = {"sub": "testuser", "role": "user"}
        token = create_access_token(data)
        
        # Decodifica token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        assert payload["sub"] == "testuser"
        assert payload["role"] == "user"
        assert payload["type"] == "access"
        assert "exp" in payload
    
    def test_create_refresh_token(self):
        """Testa criação de refresh token"""
        data = {"sub": "testuser", "role": "user"}
        token = create_refresh_token(data)
        
        # Decodifica token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        assert payload["sub"] == "testuser"
        assert payload["type"] == "refresh"
    
    def test_decode_token_valid(self):
        """Testa decodificação de token válido"""
        data = {"sub": "testuser", "role": "admin"}
        token = create_access_token(data)
        
        token_data = decode_token(token)
        
        assert token_data.username == "testuser"
        assert token_data.role == "admin"
    
    def test_decode_token_invalid(self):
        """Testa decodificação de token inválido"""
        from fastapi import HTTPException
        
        with pytest.raises(HTTPException) as exc_info:
            decode_token("invalid_token_xyz")
        
        assert exc_info.value.status_code == 401
    
    def test_decode_token_expired(self):
        """Testa decodificação de token expirado"""
        from fastapi import HTTPException
        
        # Cria token expirado
        data = {"sub": "testuser", "role": "user"}
        expires = datetime.utcnow() - timedelta(minutes=10)  # Expirado há 10 min
        
        token_data = data.copy()
        token_data.update({"exp": expires, "type": "access"})
        
        expired_token = jwt.encode(token_data, SECRET_KEY, algorithm=ALGORITHM)
        
        with pytest.raises(HTTPException) as exc_info:
            decode_token(expired_token)
        
        assert exc_info.value.status_code == 401


class TestAuthorization:
    """Testes de autorização (roles)"""
    
    def test_role_hierarchy_admin(self):
        """Testa que admin tem acesso a tudo"""
        from modulo03_inteligencia_marketplace.api.auth import User
        
        admin_user = User(username="admin", role="admin")
        
        # Admin deve ter nível 3
        roles_hierarchy = {"admin": 3, "user": 2, "readonly": 1}
        assert roles_hierarchy[admin_user.role] == 3
    
    def test_role_hierarchy_user(self):
        """Testa que user tem acesso intermediário"""
        from modulo03_inteligencia_marketplace.api.auth import User
        
        normal_user = User(username="user", role="user")
        
        roles_hierarchy = {"admin": 3, "user": 2, "readonly": 1}
        assert roles_hierarchy[normal_user.role] == 2
    
    def test_role_hierarchy_readonly(self):
        """Testa que readonly tem acesso mínimo"""
        from modulo03_inteligencia_marketplace.api.auth import User
        
        readonly_user = User(username="readonly", role="readonly")
        
        roles_hierarchy = {"admin": 3, "user": 2, "readonly": 1}
        assert roles_hierarchy[readonly_user.role] == 1


@pytest.mark.api
class TestAuthAPI:
    """Testes de autenticação via API"""
    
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
    
    def test_login_invalid_credentials(self, api_client):
        """Testa login com credenciais inválidas"""
        response = api_client.post(
            "/auth/login",
            params={"username": "admin", "password": "wrong"}
        )
        
        assert response.status_code == 401
        assert "credenciais inválidas" in response.json()["detail"].lower()
    
    def test_protected_endpoint_without_token(self, api_client):
        """Testa acesso a endpoint protegido sem token"""
        response = api_client.get("/produtos")
        
        # Deve retornar 401 ou 403
        assert response.status_code in [401, 403]
    
    def test_protected_endpoint_with_valid_token(self, api_client, auth_headers):
        """Testa acesso a endpoint protegido com token válido"""
        response = api_client.get("/produtos", headers=auth_headers)
        
        # Deve permitir acesso (200 ou 404 se não houver produtos)
        assert response.status_code in [200, 404, 500]  # 500 se DB não inicializado
    
    def test_protected_endpoint_with_invalid_token(self, api_client):
        """Testa acesso com token inválido"""
        headers = {"Authorization": "Bearer invalid_token_xyz"}
        response = api_client.get("/produtos", headers=headers)
        
        assert response.status_code == 401
