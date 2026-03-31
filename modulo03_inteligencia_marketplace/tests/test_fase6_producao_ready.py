"""
Testes da Fase 6: Produção-Ready

Auth persistente simples, gestão de segredos e health check
"""

import pytest
import tempfile
import json
from pathlib import Path
from datetime import datetime, timedelta
from fastapi.testclient import TestClient

from modulo03_inteligencia_marketplace.adapters.database.simple_auth import SimpleAuth, get_simple_auth, reset_simple_auth
from modulo03_inteligencia_marketplace.api.auth import (
    authenticate_user,
    verify_password,
    change_user_password,
    needs_password_change,
    create_access_token,
    decode_token,
    TokenData,
    User
)


@pytest.fixture
def temp_auth_file(tmp_path):
    """Arquivo de auth temporário para testes"""
    auth_file = tmp_path / ".test_auth.json"
    yield auth_file
    # Cleanup
    if auth_file.exists():
        auth_file.unlink()
    reset_simple_auth()


class TestSimpleAuth:
    """Testes do sistema de auth simples"""
    
    def test_criacao_usuario_inicial(self, temp_auth_file):
        """Testa criação automática de usuário inicial"""
        auth = SimpleAuth(auth_file=temp_auth_file)
        
        # Verifica que arquivo foi criado
        assert temp_auth_file.exists()
        
        # Verifica estrutura
        data = json.loads(temp_auth_file.read_text())
        assert "hashed_password" in data
        assert "salt" in data
        assert "created_at" in data
        assert data["warning_shown"] is False
    
    def test_verificar_senha_correta(self, temp_auth_file):
        """Testa verificação de senha correta"""
        auth = SimpleAuth(auth_file=temp_auth_file)
        
        # Senha padrão deve funcionar
        assert auth.verify_password("admin123") is True
    
    def test_verificar_senha_incorreta(self, temp_auth_file):
        """Testa verificação de senha incorreta"""
        auth = SimpleAuth(auth_file=temp_auth_file)
        
        # Senha errada deve falhar
        assert auth.verify_password("senha_errada") is False
        assert auth.verify_password("") is False
        assert auth.verify_password("123") is False
    
    def test_alterar_senha(self, temp_auth_file):
        """Testa alteração de senha"""
        auth = SimpleAuth(auth_file=temp_auth_file)
        
        # Altera senha
        result = auth.change_password("admin123", "nova_senha_segura_123")
        assert result is True
        
        # Nova senha deve funcionar
        assert auth.verify_password("nova_senha_segura_123") is True
        
        # Senha antiga não deve funcionar
        assert auth.verify_password("admin123") is False
        
        # warning_shown deve ser True
        data = json.loads(temp_auth_file.read_text())
        assert data["warning_shown"] is True
    
    def test_alterar_senha_senha_antiga_errada(self, temp_auth_file):
        """Testa alteração com senha antiga incorreta"""
        auth = SimpleAuth(auth_file=temp_auth_file)
        
        # Tenta alterar com senha antiga errada
        result = auth.change_password("senha_errada", "nova_senha")
        assert result is False
        
        # Senha original ainda deve funcionar
        assert auth.verify_password("admin123") is True
    
    def test_alterar_senha_curta_demais(self, temp_auth_file):
        """Testa validação de tamanho mínimo da senha"""
        auth = SimpleAuth(auth_file=temp_auth_file)
        
        # Tenta criar senha curta
        with pytest.raises(ValueError, match="mínimo 8 caracteres"):
            auth.change_password("admin123", "curta")
    
    def test_reset_senha(self, temp_auth_file):
        """Testa reset de senha (emergência)"""
        auth = SimpleAuth(auth_file=temp_auth_file)
        
        # Altera senha original
        auth.change_password("admin123", "senha_nova")
        
        # Reset sem precisar da senha antiga
        auth.reset_password("senha_resetada")
        
        # Nova senha deve funcionar
        assert auth.verify_password("senha_resetada") is True
        assert auth.verify_password("senha_nova") is False
    
    def test_needs_password_change(self, temp_auth_file):
        """Testa detecção de senha padrão"""
        auth = SimpleAuth(auth_file=temp_auth_file)
        
        # Inicialmente precisa trocar
        assert auth.needs_password_change() is True
        
        # Troca senha
        auth.change_password("admin123", "senha_nova_123")
        
        # Agora não precisa mais
        assert auth.needs_password_change() is False
    
    def test_last_login_atualizado(self, temp_auth_file):
        """Testa atualização de last_login"""
        auth = SimpleAuth(auth_file=temp_auth_file)
        
        # Antes do login
        stats = auth.get_stats()
        assert stats["last_login"] is None
        
        # Faz login
        auth.verify_password("admin123")
        
        # Depois do login
        stats = auth.get_stats()
        assert stats["last_login"] is not None
    
    def test_senha_hash_diferente_salts(self, temp_auth_file):
        """Testa que senhas iguais geram hashes diferentes (salts diferentes)"""
        auth1 = SimpleAuth(auth_file=temp_auth_file)
        
        # Cria segundo arquivo
        temp_auth_file2 = temp_auth_file.parent / ".test_auth2.json"
        auth2 = SimpleAuth(auth_file=temp_auth_file2)
        
        # Mesma senha padrão
        data1 = json.loads(temp_auth_file.read_text())
        data2 = json.loads(temp_auth_file2.read_text())
        
        # Hashes devem ser diferentes (salts diferentes)
        assert data1["hashed_password"] != data2["hashed_password"]
        assert data1["salt"] != data2["salt"]
        
        # Cleanup
        if temp_auth_file2.exists():
            temp_auth_file2.unlink()
    
    def test_singleton_pattern(self, temp_auth_file):
        """Testa padrão singleton"""
        reset_simple_auth()
        
        # Duas chamadas retornam mesma instância
        auth1 = get_simple_auth(temp_auth_file)
        auth2 = get_simple_auth(temp_auth_file)
        
        assert auth1 is auth2
    
    def test_singleton_reset(self, temp_auth_file):
        """Testa reset do singleton"""
        auth1 = get_simple_auth(temp_auth_file)
        reset_simple_auth()
        auth2 = get_simple_auth(temp_auth_file)
        
        # Após reset, são instâncias diferentes
        assert auth1 is not auth2


class TestAPIAuthIntegration:
    """Testes de integração da API com auth persistente"""
    
    def test_authenticate_user_sucesso(self, temp_auth_file):
        """Testa autenticação bem-sucedida"""
        # Cria auth
        SimpleAuth(auth_file=temp_auth_file)
        
        user = authenticate_user("admin", "admin123")
        assert user is not None
        assert user.username == "admin"
        assert user.role == "admin"
        assert user.disabled is False
    
    def test_authenticate_user_username_errado(self, temp_auth_file):
        """Testa autenticação com username errado"""
        SimpleAuth(auth_file=temp_auth_file)
        
        user = authenticate_user("usuario_errado", "admin123")
        assert user is None
    
    def test_authenticate_user_senha_errada(self, temp_auth_file):
        """Testa autenticação com senha errada"""
        SimpleAuth(auth_file=temp_auth_file)
        
        user = authenticate_user("admin", "senha_errada")
        assert user is None
    
    def test_verify_password_funcao(self, temp_auth_file):
        """Testa função verify_password da API"""
        SimpleAuth(auth_file=temp_auth_file)
        
        assert verify_password("admin123") is True
        assert verify_password("errada") is False
    
    def test_change_user_password_api(self, temp_auth_file):
        """Testa função de alterar senha da API"""
        SimpleAuth(auth_file=temp_auth_file)
        
        # Altera senha via API
        result = change_user_password("admin123", "nova_senha_api_123")
        assert result is True
        
        # Verifica que senha foi alterada
        assert verify_password("nova_senha_api_123") is True
        assert verify_password("admin123") is False
    
    def test_change_user_password_senha_antiga_errada(self, temp_auth_file):
        """Testa alteração com senha antiga errada via API"""
        SimpleAuth(auth_file=temp_auth_file)
        
        result = change_user_password("errada", "nova_senha")
        assert result is False
    
    def test_change_user_password_senha_curta(self, temp_auth_file):
        """Testa validação de senha curta via API"""
        SimpleAuth(auth_file=temp_auth_file)
        
        with pytest.raises(Exception) as exc_info:
            change_user_password("admin123", "curta")
        
        assert "8 caracteres" in str(exc_info.value)
    
    def test_needs_password_change_funcao(self, temp_auth_file):
        """Testa função de verificação de senha padrão"""
        SimpleAuth(auth_file=temp_auth_file)
        
        assert needs_password_change() is True
        
        # Altera senha
        change_user_password("admin123", "senha_nova_123")
        
        assert needs_password_change() is False
    
    def test_create_access_token(self):
        """Testa criação de token JWT"""
        token = create_access_token(data={"sub": "admin", "role": "admin"})
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_decode_token_valido(self):
        """Testa decodificação de token válido"""
        # Cria token
        token = create_access_token(data={"sub": "admin", "role": "admin"})
        
        # Decodifica
        token_data = decode_token(token)
        
        assert token_data.username == "admin"
        assert token_data.exp is not None
    
    def test_decode_token_expirado(self):
        """Testa decodificação de token expirado"""
        from datetime import timedelta
        
        # Cria token expirado
        expired_token = create_access_token(
            data={"sub": "admin"},
            expires_delta=timedelta(seconds=-1)  # Já expirado
        )
        
        # Tenta decodificar
        with pytest.raises(Exception) as exc_info:
            decode_token(expired_token)
        
        assert "Token inválido" in str(exc_info.value)
    
    def test_decode_token_invalido(self):
        """Testa decodificação de token inválido"""
        with pytest.raises(Exception) as exc_info:
            decode_token("token_invalido_123")
        
        assert "Token inválido" in str(exc_info.value)


class TestHealthCheckEndpoint:
    """Testes do endpoint de health check"""
    
    def test_health_check_retorna_200(self, api_client, temp_auth_file):
        """Testa que health check retorna 200"""
        # Cria usuário para auth
        SimpleAuth(auth_file=temp_auth_file)
        
        response = api_client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert "timestamp" in data
        assert "componentes" in data
    
    def test_health_check_componentes(self, api_client, temp_auth_file):
        """Testa estrutura dos componentes no health check"""
        SimpleAuth(auth_file=temp_auth_file)
        
        response = api_client.get("/health")
        data = response.json()
        
        componentes = data["componentes"]
        assert "pipeline" in componentes
        assert "cache" in componentes
        assert "database_vetorial" in componentes
        assert "auth" in componentes
    
    def test_health_check_auth_status(self, api_client, temp_auth_file):
        """Testa status do componente auth no health check"""
        SimpleAuth(auth_file=temp_auth_file)
        
        response = api_client.get("/health")
        data = response.json()
        
        auth_status = data["componentes"]["auth"]
        assert auth_status["status"] == "ok"
        assert "needs_password_change" in auth_status
        assert auth_status["needs_password_change"] is True  # Senha padrão
    
    def test_health_check_timestamp_formato(self, api_client, temp_auth_file):
        """Testa formato do timestamp"""
        SimpleAuth(auth_file=temp_auth_file)
        
        response = api_client.get("/health")
        data = response.json()
        
        # Deve ser ISO format
        timestamp = data["timestamp"]
        try:
            datetime.fromisoformat(timestamp)
        except ValueError:
            pytest.fail("Timestamp não está em formato ISO")


class TestAuthFlowEndToEnd:
    """Testes end-to-end do fluxo de autenticação"""
    
    def test_login_com_senha_correta(self, api_client, temp_auth_file):
        """Testa login com credenciais válidas"""
        SimpleAuth(auth_file=temp_auth_file)
        
        response = api_client.post(
            "/auth/login",
            params={"username": "admin", "password": "admin123"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_com_senha_errada(self, api_client, temp_auth_file):
        """Testa login com senha incorreta"""
        SimpleAuth(auth_file=temp_auth_file)
        
        response = api_client.post(
            "/auth/login",
            params={"username": "admin", "password": "senha_errada"}
        )
        
        assert response.status_code == 401
        assert "Credenciais inválidas" in response.json()["detail"]
    
    def test_login_com_username_errado(self, api_client, temp_auth_file):
        """Testa login com username incorreto"""
        SimpleAuth(auth_file=temp_auth_file)
        
        response = api_client.post(
            "/auth/login",
            params={"username": "usuario_errado", "password": "admin123"}
        )
        
        assert response.status_code == 401
    
    def test_acesso_endpoint_protegido_sem_token(self, api_client, temp_auth_file):
        """Testa acesso negado sem token"""
        SimpleAuth(auth_file=temp_auth_file)
        
        response = api_client.post(
            "/consolidar",
            json={
                "arquivos": [],
                "categorizar": False,
                "indexar": False
            }
        )
        
        assert response.status_code == 403  # Forbidden - requer auth
    
    def test_acesso_endpoint_protegido_com_token(self, api_client, temp_auth_file):
        """Testa acesso permitido com token válido"""
        SimpleAuth(auth_file=temp_auth_file)
        
        # Faz login
        login_response = api_client.post(
            "/auth/login",
            params={"username": "admin", "password": "admin123"}
        )
        token = login_response.json()["access_token"]
        
        # Acessa endpoint protegido
        response = api_client.post(
            "/consolidar",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "arquivos": [],
                "categorizar": False,
                "indexar": False
            }
        )
        
        # Deve aceitar (pode dar erro por falta de arquivos, mas não 403)
        assert response.status_code != 403
    
    def test_token_expirado_rejeitado(self, api_client, temp_auth_file):
        """Testa que token expirado é rejeitado"""
        SimpleAuth(auth_file=temp_auth_file)
        
        # Cria token expirado manualmente
        expired_token = create_access_token(
            data={"sub": "admin"},
            expires_delta=timedelta(seconds=-1)
        )
        
        # Tenta acessar com token expirado
        response = api_client.post(
            "/consolidar",
            headers={"Authorization": f"Bearer {expired_token}"},
            json={"arquivos": []}
        )
        
        assert response.status_code == 401  # Unauthorized


# ==================== ESTATÍSTICAS ====================

pytestmark = pytest.mark.fase6
