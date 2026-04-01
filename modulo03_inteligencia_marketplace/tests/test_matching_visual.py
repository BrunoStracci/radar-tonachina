"""
Testes para endpoint POST /matching-visual

Testa matching visual de produtos usando CLIP
"""

import pytest
from unittest.mock import patch, MagicMock

from modulo03_inteligencia_marketplace.core.produto_unificado import (
    ProdutoUnificado,
    Preco,
    Codigos,
    Dimensoes,
    Imagens,
    Embeddings,
)


@pytest.fixture
def produtos_com_imagens():
    """Produtos com URLs de imagem para testes"""
    produtos = []
    for i in range(5):
        p = ProdutoUnificado(
            id_interno=f"PROD{i:03d}",
            fornecedor="emilar",
            sku=f"SKU{i:03d}",
            titulo=f"Produto Teste {i}",
            preco=Preco(preco_custo=100.0 + i * 10),
            codigos=Codigos(),
            dimensoes=Dimensoes(),
            imagens=Imagens(imagem_principal=f"https://example.com/img{i}.jpg"),
            embeddings=Embeddings(),
        )
        produtos.append(p)
    return produtos


@pytest.fixture
def mock_pareador_visual():
    """Mock do pareador visual"""
    mock = MagicMock()

    def mock_encontrar_matches(url_imagem_query, produtos_candidatos, threshold=70.0, top_k=5):
        # Retorna matches simulados
        matches = []
        for i, p in enumerate(produtos_candidatos[:top_k]):
            score = 95.0 - i * 5  # Decrescente
            if score >= threshold:
                matches.append(
                    {
                        "id_produto": p.id_interno,
                        "titulo": p.titulo,
                        "fornecedor": p.fornecedor,
                        "score_visual": round(score, 2),
                        "url_imagem": p.imagens.imagem_principal,
                        "preco_custo": p.preco.preco_custo if p.preco else None,
                        "categoria": None,
                    }
                )
        return matches

    def mock_comparar_combinado(
        url_imagem, titulo, produtos, peso_visual=0.5, peso_texto=0.5, threshold=60.0
    ):
        matches = []
        for p in produtos:
            score_visual = 85.0
            score_texto = 75.0
            score_combinado = score_visual * peso_visual + score_texto * peso_texto

            if score_combinado >= threshold:
                matches.append(
                    {
                        "id_produto": p.id_interno,
                        "titulo": p.titulo,
                        "fornecedor": p.fornecedor,
                        "score_combinado": round(score_combinado, 2),
                        "score_visual": round(score_visual, 2),
                        "score_texto": round(score_texto, 2),
                        "metodo": "hybrid",
                        "url_imagem": p.imagens.imagem_principal,
                        "preco_custo": p.preco.preco_custo if p.preco else None,
                    }
                )
        return matches

    mock.encontrar_matches_visuais = mock_encontrar_matches
    mock.comparar_produto_marketplace = mock_comparar_combinado

    return mock


class TestMatchingVisualEndpoint:
    """Testes do endpoint POST /matching-visual"""

    def test_matching_visual_sem_auth_retorna_403(self, api_client):
        """Testa que endpoint requer autenticação"""
        response = api_client.post(
            "/matching-visual", json={"url_imagem": "https://example.com/query.jpg"}
        )
        assert response.status_code == 403

    def test_matching_visual_apenas_imagem(
        self, api_client, auth_headers, produtos_com_imagens, mock_pareador_visual
    ):
        """Testa matching apenas por imagem (sem título)"""
        with (
            patch("modulo03_inteligencia_marketplace.api.main.pipeline") as mock_pipeline,
            patch(
                "modulo03_inteligencia_marketplace.api.main.get_pareador_visual"
            ) as mock_get_pareador,
        ):

            mock_pipeline.consolidador.produtos_unificados = produtos_com_imagens
            mock_get_pareador.return_value = mock_pareador_visual

            response = api_client.post(
                "/matching-visual",
                headers=auth_headers,
                json={"url_imagem": "https://example.com/query.jpg", "threshold": 70.0, "top_k": 3},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "sucesso"
            assert data["url_imagem_query"] == "https://example.com/query.jpg"
            assert data["total_matches"] > 0
            assert len(data["matches"]) <= 3

            # Verifica que método é visual_only
            for match in data["matches"]:
                assert match["metodo"] == "visual_only"
                assert "score_visual" in match
                assert match["score_visual"] >= 70.0

    def test_matching_visual_combinado(
        self, api_client, auth_headers, produtos_com_imagens, mock_pareador_visual
    ):
        """Testa matching combinado texto + visual"""
        with (
            patch("modulo03_inteligencia_marketplace.api.main.pipeline") as mock_pipeline,
            patch(
                "modulo03_inteligencia_marketplace.api.main.get_pareador_visual"
            ) as mock_get_pareador,
        ):

            mock_pipeline.consolidador.produtos_unificados = produtos_com_imagens
            mock_get_pareador.return_value = mock_pareador_visual

            response = api_client.post(
                "/matching-visual",
                headers=auth_headers,
                json={
                    "url_imagem": "https://example.com/query.jpg",
                    "titulo": "Smartphone Samsung Galaxy",
                    "peso_visual": 0.6,
                    "peso_texto": 0.4,
                    "threshold": 60.0,
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "sucesso"

            # Verifica método híbrido
            for match in data["matches"]:
                assert match["metodo"] == "hybrid"
                assert "score_visual" in match
                assert "score_texto" in match
                assert "score_combinado" in match

    def test_matching_visual_threshold_alto_retorna_poucos(
        self, api_client, auth_headers, produtos_com_imagens, mock_pareador_visual
    ):
        """Testa que threshold alto filtra mais resultados"""
        with (
            patch("modulo03_inteligencia_marketplace.api.main.pipeline") as mock_pipeline,
            patch(
                "modulo03_inteligencia_marketplace.api.main.get_pareador_visual"
            ) as mock_get_pareador,
        ):

            mock_pipeline.consolidador.produtos_unificados = produtos_com_imagens
            mock_get_pareador.return_value = mock_pareador_visual

            # Threshold alto (90%)
            response = api_client.post(
                "/matching-visual",
                headers=auth_headers,
                json={"url_imagem": "https://example.com/query.jpg", "threshold": 90.0},
            )

            assert response.status_code == 200
            data_alto = response.json()

            # Threshold baixo (50%)
            response = api_client.post(
                "/matching-visual",
                headers=auth_headers,
                json={"url_imagem": "https://example.com/query.jpg", "threshold": 50.0},
            )

            data_baixo = response.json()

            # Threshold alto deve retornar menos resultados
            assert data_alto["total_matches"] <= data_baixo["total_matches"]

    def test_matching_visual_sem_produtos_retorna_400(self, api_client, auth_headers):
        """Testa erro quando não há produtos consolidados"""
        with patch("modulo03_inteligencia_marketplace.api.main.pipeline") as mock_pipeline:
            mock_pipeline.consolidador.produtos_unificados = []

            response = api_client.post(
                "/matching-visual",
                headers=auth_headers,
                json={"url_imagem": "https://example.com/query.jpg"},
            )

            assert response.status_code == 400
            assert "Nenhum produto consolidado" in response.json()["detail"]

    def test_matching_visual_top_k_limita_resultados(
        self, api_client, auth_headers, produtos_com_imagens, mock_pareador_visual
    ):
        """Testa que top_k limita número de resultados"""
        with (
            patch("modulo03_inteligencia_marketplace.api.main.pipeline") as mock_pipeline,
            patch(
                "modulo03_inteligencia_marketplace.api.main.get_pareador_visual"
            ) as mock_get_pareador,
        ):

            mock_pipeline.consolidador.produtos_unificados = produtos_com_imagens
            mock_get_pareador.return_value = mock_pareador_visual

            response = api_client.post(
                "/matching-visual",
                headers=auth_headers,
                json={
                    "url_imagem": "https://example.com/query.jpg",
                    "top_k": 2,
                    "threshold": 0,  # Baixo para ter mais candidatos
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["total_matches"] <= 2
            assert len(data["matches"]) <= 2

    def test_response_contem_campos_obrigatorios(
        self, api_client, auth_headers, produtos_com_imagens, mock_pareador_visual
    ):
        """Testa estrutura completa da response"""
        with (
            patch("modulo03_inteligencia_marketplace.api.main.pipeline") as mock_pipeline,
            patch(
                "modulo03_inteligencia_marketplace.api.main.get_pareador_visual"
            ) as mock_get_pareador,
        ):

            mock_pipeline.consolidador.produtos_unificados = produtos_com_imagens
            mock_get_pareador.return_value = mock_pareador_visual

            response = api_client.post(
                "/matching-visual",
                headers=auth_headers,
                json={"url_imagem": "https://example.com/query.jpg"},
            )

            assert response.status_code == 200
            data = response.json()

            # Campos da response
            assert "status" in data
            assert "url_imagem_query" in data
            assert "total_matches" in data
            assert "matches" in data
            assert "tempo_segundos" in data
            assert "timestamp" in data

            # Campos de cada match
            if data["matches"]:
                match = data["matches"][0]
                assert "id_produto" in match
                assert "titulo" in match
                assert "fornecedor" in match
                assert "score_visual" in match
                assert "score_combinado" in match
                assert "metodo" in match
                assert "url_imagem" in match

    def test_pesos_invalidos_retorna_erro(self, api_client, auth_headers):
        """Testa validação de pesos (deve ser entre 0 e 1)"""
        response = api_client.post(
            "/matching-visual",
            headers=auth_headers,
            json={
                "url_imagem": "https://example.com/query.jpg",
                "peso_visual": 1.5,  # Inválido: > 1
            },
        )

        assert response.status_code == 422  # Validation error

    def test_threshold_invalido_retorna_erro(self, api_client, auth_headers):
        """Testa validação de threshold (deve ser entre 0 e 100)"""
        response = api_client.post(
            "/matching-visual",
            headers=auth_headers,
            json={
                "url_imagem": "https://example.com/query.jpg",
                "threshold": 150,  # Inválido: > 100
            },
        )

        assert response.status_code == 422  # Validation error

    def test_matching_visual_produtos_sem_imagem_sao_ignorados(
        self, api_client, auth_headers, mock_pareador_visual
    ):
        """Testa que produtos sem imagem não aparecem nos matches"""
        # Cria produtos, alguns sem imagem
        produtos = []
        for i in range(5):
            p = ProdutoUnificado(
                id_interno=f"PROD{i:03d}",
                fornecedor="emilar",
                sku=f"SKU{i:03d}",
                titulo=f"Produto {i}",
                preco=Preco(preco_custo=100.0),
                codigos=Codigos(),
                dimensoes=Dimensoes(),
                imagens=Imagens(
                    imagem_principal=f"https://example.com/img{i}.jpg" if i % 2 == 0 else None
                ),
                embeddings=Embeddings(),
            )
            produtos.append(p)

        with (
            patch("modulo03_inteligencia_marketplace.api.main.pipeline") as mock_pipeline,
            patch(
                "modulo03_inteligencia_marketplace.api.main.get_pareador_visual"
            ) as mock_get_pareador,
        ):

            mock_pipeline.consolidador.produtos_unificados = produtos

            # Mock que só retorna produtos com imagem
            def mock_encontrar(url_imagem_query, produtos_candidatos, threshold=70.0, top_k=5):
                return [
                    {
                        "id_produto": p.id_interno,
                        "titulo": p.titulo,
                        "fornecedor": p.fornecedor,
                        "score_visual": 85.0,
                        "url_imagem": p.imagens.imagem_principal,
                    }
                    for p in produtos_candidatos
                    if p.imagens.imagem_principal is not None
                ][:top_k]

            mock_pareador_visual.encontrar_matches_visuais = mock_encontrar
            mock_get_pareador.return_value = mock_pareador_visual

            response = api_client.post(
                "/matching-visual",
                headers=auth_headers,
                json={"url_imagem": "https://example.com/query.jpg"},
            )

            assert response.status_code == 200
            data = response.json()

            # Deve retornar apenas produtos com imagem (índices pares: 0, 2, 4)
            assert data["total_matches"] <= 3


class TestMatchingVisualPerformance:
    """Testes de performance do matching visual"""

    def test_tempo_resposta_aceitavel(
        self, api_client, auth_headers, produtos_com_imagens, mock_pareador_visual
    ):
        """Testa que resposta é retornada em tempo aceitável"""
        import time

        with (
            patch("modulo03_inteligencia_marketplace.api.main.pipeline") as mock_pipeline,
            patch(
                "modulo03_inteligencia_marketplace.api.main.get_pareador_visual"
            ) as mock_get_pareador,
        ):

            mock_pipeline.consolidador.produtos_unificados = produtos_com_imagens
            mock_get_pareador.return_value = mock_pareador_visual

            inicio = time.time()

            response = api_client.post(
                "/matching-visual",
                headers=auth_headers,
                json={"url_imagem": "https://example.com/query.jpg"},
            )

            tempo_total = time.time() - inicio

            assert response.status_code == 200
            assert tempo_total < 5.0  # Deve responder em menos de 5 segundos

            data = response.json()
            assert data["tempo_segundos"] < 5.0


# ==================== MARKERS ====================

pytestmark = [pytest.mark.fase7, pytest.mark.api, pytest.mark.slow]
