"""
Testes para endpoint POST /categorizar-lote

Testa categorização de produtos já consolidados via API
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import numpy as np

from modulo03_inteligencia_marketplace.core.produto_unificado import (
    ProdutoUnificado,
    Preco,
    CategorizacaoML,
    Codigos,
    Dimensoes,
    Imagens,
    Embeddings
)


@pytest.fixture
def mock_produtos_consolidados():
    """Mock de produtos já consolidados"""
    produtos = []
    for i in range(5):
        p = ProdutoUnificado(
            id_interno=f"PROD{i:03d}",
            fornecedor="emilar",
            sku=f"SKU{i:03d}",
            titulo=f"Produto de Teste {i}",
            descricao=f"Descrição do produto {i}",
            preco=Preco(preco_custo=100.0 + i * 10),
            codigos=Codigos(),
            dimensoes=Dimensoes(),
            imagens=Imagens(imagem_principal="https://example.com/img.jpg"),
            categorizacao=CategorizacaoML(),  # Sem categorização inicial
            embeddings=Embeddings()
        )
        produtos.append(p)
    return produtos


@pytest.fixture
def mock_categorizador():
    """Mock do categorizador ML"""
    mock = MagicMock()
    
    def mock_categorizar_lote(produtos, usar_imagem=False, mostrar_progresso=False):
        # Simula categorização
        for p in produtos:
            p.categorizacao = CategorizacaoML(
                categoria_shopee=f"Categoria Shopee {p.id_interno}",
                score_shopee=85.0,
                categoria_ml=f"Categoria ML {p.id_interno}",
                score_ml=90.0,
                requer_revisao=False,
                metodo_categorizacao="sentence_transformer"
            )
        
        return {
            'total_produtos': len(produtos),
            'categorizados': len(produtos),
            'requerem_revisao': 0,
            'taxa_sucesso': 100.0,
            'taxa_revisao': 0.0
        }
    
    mock.categorizar_lote = mock_categorizar_lote
    mock.categorias_shopee = [{'nome': 'Cat 1', 'id': '1'}]
    mock.categorias_ml = [{'nome': 'Cat 2', 'id': '2'}]
    
    return mock


class TestCategorizarLoteEndpoint:
    """Testes do endpoint POST /categorizar-lote"""
    
    def test_categorizar_lote_sem_auth_retorna_403(self, api_client):
        """Testa que endpoint requer autenticação"""
        response = api_client.post(
            "/categorizar-lote",
            json={}
        )
        assert response.status_code == 403
    
    def test_categorizar_todos_produtos(self, api_client, auth_headers, mock_produtos_consolidados, mock_categorizador):
        """Testa categorização de todos os produtos"""
        # Mock do pipeline
        with patch('modulo03_inteligencia_marketplace.api.main.pipeline') as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = mock_produtos_consolidados
            mock_pipeline.categorizador = mock_categorizador
            
            response = api_client.post(
                "/categorizar-lote",
                headers=auth_headers,
                json={
                    "ids_produtos": None,  # Todos
                    "usar_imagem": False,
                    "force_reprocess": False
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data['status'] == 'sucesso'
            assert data['total_processado'] == 5
            assert data['categorizados'] == 5
            assert len(data['produtos']) == 5
    
    def test_categorizar_produtos_especificos(self, api_client, auth_headers, mock_produtos_consolidados, mock_categorizador):
        """Testa categorização de IDs específicos"""
        with patch('modulo03_inteligencia_marketplace.api.main.pipeline') as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = mock_produtos_consolidados
            mock_pipeline.categorizador = mock_categorizador
            
            response = api_client.post(
                "/categorizar-lote",
                headers=auth_headers,
                json={
                    "ids_produtos": ["PROD001", "PROD003"],
                    "usar_imagem": False,
                    "force_reprocess": False
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data['total_processado'] == 2
            assert len(data['produtos']) == 2
            ids_retornados = [p['id_interno'] for p in data['produtos']]
            assert "PROD001" in ids_retornados
            assert "PROD003" in ids_retornados
    
    def test_categorizar_produtos_ja_categorizados_pula(self, api_client, auth_headers, mock_produtos_consolidados, mock_categorizador):
        """Testa que produtos já categorizados são pulados (sem force_reprocess)"""
        # Marca alguns como já categorizados
        mock_produtos_consolidados[0].categorizacao.categoria_shopee = "Já categorizado"
        mock_produtos_consolidados[1].categorizacao.categoria_shopee = "Já categorizado"
        
        with patch('modulo03_inteligencia_marketplace.api.main.pipeline') as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = mock_produtos_consolidados
            mock_pipeline.categorizador = mock_categorizador
            
            response = api_client.post(
                "/categorizar-lote",
                headers=auth_headers,
                json={
                    "ids_produtos": None,
                    "force_reprocess": False
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            # Apenas 3 produtos não categorizados
            assert data['total_processado'] == 3
    
    def test_force_reprocess_recategoriza_todos(self, api_client, auth_headers, mock_produtos_consolidados, mock_categorizador):
        """Testa que force_reprocess recategoriza todos"""
        # Marca todos como já categorizados
        for p in mock_produtos_consolidados:
            p.categorizacao.categoria_shopee = "Já categorizado"
        
        with patch('modulo03_inteligencia_marketplace.api.main.pipeline') as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = mock_produtos_consolidados
            mock_pipeline.categorizador = mock_categorizador
            
            response = api_client.post(
                "/categorizar-lote",
                headers=auth_headers,
                json={
                    "force_reprocess": True
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data['total_processado'] == 5
    
    def test_categorizar_sem_produtos_retorna_400(self, api_client, auth_headers):
        """Testa erro quando não há produtos consolidados"""
        with patch('modulo03_inteligencia_marketplace.api.main.pipeline') as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = []
            
            response = api_client.post(
                "/categorizar-lote",
                headers=auth_headers,
                json={}
            )
            
            assert response.status_code == 400
            assert "Nenhum produto consolidado" in response.json()['detail']
    
    def test_categorizar_todos_ja_categorizados_retorna_400(self, api_client, auth_headers, mock_produtos_consolidados):
        """Testa erro quando todos já estão categorizados"""
        # Marca todos como categorizados
        for p in mock_produtos_consolidados:
            p.categorizacao.categoria_shopee = "Categoria"
        
        with patch('modulo03_inteligencia_marketplace.api.main.pipeline') as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = mock_produtos_consolidados
            
            response = api_client.post(
                "/categorizar-lote",
                headers=auth_headers,
                json={
                    "force_reprocess": False
                }
            )
            
            assert response.status_code == 400
            assert "todos já categorizados" in response.json()['detail']
    
    def test_response_contem_campos_corretos(self, api_client, auth_headers, mock_produtos_consolidados, mock_categorizador):
        """Testa estrutura completa da response"""
        with patch('modulo03_inteligencia_marketplace.api.main.pipeline') as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = mock_produtos_consolidados
            mock_pipeline.categorizador = mock_categorizador
            
            response = api_client.post(
                "/categorizar-lote",
                headers=auth_headers,
                json={}
            )
            
            assert response.status_code == 200
            data = response.json()
            
            # Campos obrigatórios
            assert 'status' in data
            assert 'total_processado' in data
            assert 'categorizados' in data
            assert 'requerem_revisao' in data
            assert 'taxa_sucesso' in data
            assert 'produtos' in data
            assert 'tempo_segundos' in data
            assert 'timestamp' in data
            
            # Produtos
            produto = data['produtos'][0]
            assert 'id_interno' in produto
            assert 'titulo' in produto
            assert 'categoria_shopee' in produto
            assert 'score_shopee' in produto
            assert 'categoria_ml' in produto
            assert 'score_ml' in produto
            assert 'requer_revisao' in produto
            assert 'metodo' in produto
    
    def test_categorizar_com_usar_imagem(self, api_client, auth_headers, mock_produtos_consolidados, mock_categorizador):
        """Testa categorização com análise de imagem (CLIP)"""
        with patch('modulo03_inteligencia_marketplace.api.main.pipeline') as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = mock_produtos_consolidados
            mock_pipeline.categorizador = mock_categorizador
            
            response = api_client.post(
                "/categorizar-lote",
                headers=auth_headers,
                json={
                    "usar_imagem": True
                }
            )
            
            assert response.status_code == 200
            # Verifica que categorizador foi chamado com usar_imagem=True
            mock_categorizador.categorizar_lote.assert_called_once()
            call_kwargs = mock_categorizador.categorizar_lote.call_args[1]
            assert call_kwargs['usar_imagem'] is True


class TestCategorizacaoStats:
    """Testes de estatísticas da categorização"""
    
    def test_taxa_sucesso_calculada_corretamente(self, api_client, auth_headers, mock_produtos_consolidados):
        """Testa cálculo da taxa de sucesso"""
        mock_cat = MagicMock()
        
        def categorizar_com_erros(produtos, usar_imagem=False, mostrar_progresso=False):
            # Simula 1 erro
            for i, p in enumerate(produtos):
                if i == 0:
                    p.categorizacao = CategorizacaoML()
                else:
                    p.categorizacao = CategorizacaoML(
                        categoria_shopee="Cat",
                        score_shopee=80.0
                    )
            
            return {
                'total_produtos': len(produtos),
                'categorizados': len(produtos) - 1,
                'requerem_revisao': 0,
                'taxa_sucesso': ((len(produtos) - 1) / len(produtos)) * 100
            }
        
        mock_cat.categorizar_lote = categorizar_com_erros
        
        with patch('modulo03_inteligencia_marketplace.api.main.pipeline') as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = mock_produtos_consolidados
            mock_pipeline.categorizador = mock_cat
            
            response = api_client.post(
                "/categorizar-lote",
                headers=auth_headers,
                json={
                    "force_reprocess": True
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data['taxa_sucesso'] == 80.0  # 4 de 5 = 80%


class TestCategorizacaoRevisao:
    """Testes de flag 'requer_revisao'"""
    
    def test_produtos_baixo_score_marcam_revisao(self, api_client, auth_headers, mock_produtos_consolidados):
        """Testa que produtos com score < 70 são marcados para revisão"""
        mock_cat = MagicMock()
        
        def categorizar_com_scores_baixos(produtos, usar_imagem=False, mostrar_progresso=False):
            for p in produtos:
                p.categorizacao = CategorizacaoML(
                    categoria_shopee="Cat",
                    score_shopee=60.0,  # Baixo
                    categoria_ml="Cat ML",
                    score_ml=65.0,  # Baixo
                    requer_revisao=True  # Score médio < 70
                )
            
            return {
                'total_produtos': len(produtos),
                'categorizados': len(produtos),
                'requerem_revisao': len(produtos),
                'taxa_sucesso': 100.0
            }
        
        mock_cat.categorizar_lote = categorizar_com_scores_baixos
        
        with patch('modulo03_inteligencia_marketplace.api.main.pipeline') as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = mock_produtos_consolidados
            mock_pipeline.categorizador = mock_cat
            
            response = api_client.post(
                "/categorizar-lote",
                headers=auth_headers,
                json={}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data['requerem_revisao'] == 5
            
            for p in data['produtos']:
                assert p['requer_revisao'] is True


# ==================== MARKERS ====================

pytestmark = [pytest.mark.fase7, pytest.mark.api]
