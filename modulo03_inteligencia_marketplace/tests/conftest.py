"""
Fixtures compartilhadas para testes

Fixtures disponíveis:
- test_db_path: Path para database de teste
- test_settings: Configurações de teste
- mock_produto: Produto de teste
- api_client: Cliente de teste da API
- auth_headers: Headers com token JWT
"""

import pytest
import tempfile
from pathlib import Path
from typing import Dict
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient
from modulo03_inteligencia_marketplace.core.produto_unificado import (
    ProdutoUnificado,
    Preco,
    Codigos,
    Dimensoes,
    Imagens,
    CategorizacaoML,
    Embeddings
)
from modulo03_inteligencia_marketplace.config.config import Settings


@pytest.fixture(scope="session")
def test_settings():
    """Configurações para ambiente de teste"""
    return Settings(
        ENVIRONMENT="test",
        DEBUG=True,
        SECRET_KEY="test_secret_key_12345",
        ALLOWED_ORIGINS=["http://testserver"],
        DATABASE_PATH=Path("test_data/database_vetorial"),
        CACHE_DB_PATH=Path("test_data/cache_embeddings.db"),
        LAZY_LOAD_MODELS=False,  # Desabilita para testes mais rápidos
        LOG_LEVEL="ERROR"  # Menos verbose em testes
    )


@pytest.fixture
def test_db_path(tmp_path):
    """Path temporário para database de teste"""
    db_path = tmp_path / "test_cache.db"
    yield db_path
    # Cleanup
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def mock_produto():
    """Produto de teste completo"""
    return ProdutoUnificado(
        id_interno="TEST001",
        fornecedor="emilar",
        sku="SKU123",
        titulo="Produto de Teste",
        descricao="Descrição do produto de teste",
        categoria_fornecedor="Eletrônicos",
        preco=Preco(
            preco_custo=100.00,
            preco_venda=150.00,
            margem_percentual=33.33
        ),
        codigos=Codigos(
            ean13="7891234567890",
            mpn="MPN123"
        ),
        dimensoes=Dimensoes(
            peso_kg=1.5,
            largura_cm=10.0,
            altura_cm=20.0,
            profundidade_cm=5.0
        ),
        imagens=Imagens(
            imagem_principal="https://example.com/image.jpg"
        ),
        categorizacao=CategorizacaoML(
            categoria_shopee="Eletrônicos > Smartphones",
            score_shopee=85.5,
            categoria_ml="Celulares e Telefones",
            score_ml=90.0
        ),
        embeddings=Embeddings()
    )


@pytest.fixture
def mock_produtos_lista(mock_produto):
    """Lista de produtos de teste"""
    produtos = []
    for i in range(5):
        produto = ProdutoUnificado(
            id_interno=f"TEST{i:03d}",
            fornecedor="emilar",
            sku=f"SKU{i:03d}",
            titulo=f"Produto {i}",
            preco=Preco(preco_custo=100.0 + i * 10),
            codigos=Codigos(),
            dimensoes=Dimensoes(),
            imagens=Imagens(),
            categorizacao=CategorizacaoML(),
            embeddings=Embeddings()
        )
        produtos.append(produto)
    return produtos


@pytest.fixture
def api_client(test_settings):
    """Cliente de teste da API FastAPI"""
    from modulo03_inteligencia_marketplace.api.main import app
    
    # Override settings
    from modulo03_inteligencia_marketplace.config.config import settings
    for key, value in test_settings.dict().items():
        setattr(settings, key, value)
    
    client = TestClient(app)
    yield client


@pytest.fixture
def auth_token(api_client):
    """Token JWT válido para testes"""
    response = api_client.post(
        "/auth/login",
        params={"username": "admin", "password": "admin123"}
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def auth_headers(auth_token):
    """Headers com autenticação para testes"""
    return {"Authorization": f"Bearer {auth_token}"}


@pytest.fixture
def mock_csv_file(tmp_path):
    """Arquivo CSV de teste"""
    csv_path = tmp_path / "test_produtos.csv"
    csv_content = """codigo,titulo,preco,ean,estoque
SKU001,Produto 1,100.00,7891234567890,10
SKU002,Produto 2,200.00,7891234567891,20
SKU003,Produto 3,300.00,7891234567892,30
"""
    csv_path.write_text(csv_content, encoding='utf-8')
    yield csv_path
    # Cleanup
    if csv_path.exists():
        csv_path.unlink()


@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset singletons entre testes"""
    yield
    # Cleanup após cada teste
    from modulo03_inteligencia_marketplace.services.model_manager import ModelManager
    from modulo03_inteligencia_marketplace.api.rate_limiter import rate_limiter
    
    # Reset model manager
    if hasattr(ModelManager, '_instance'):
        ModelManager._instance = None
    
    # Reset rate limiter
    rate_limiter.requests.clear()
