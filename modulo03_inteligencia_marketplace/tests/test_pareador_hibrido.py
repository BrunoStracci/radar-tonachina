import numpy as np
import pytest
import sys
import types

from modulo03_inteligencia_marketplace.core.entidades import ProdutoFornecedor, ProdutoMarketplace
from modulo03_inteligencia_marketplace.services.pareador_produtos import PareadorProdutos
from modulo03_traducao_match.motor_hibrido import MotorHibrido


@pytest.mark.asyncio
async def test_motor_hibrido_faz_fallback_para_texto_sem_imagens(monkeypatch):
    motor = MotorHibrido()

    monkeypatch.setattr(motor, "_score_textual", lambda *_: 82.5)
    monkeypatch.setattr(motor, "_verificar_veto_tecnico", lambda *_: False)

    score = await motor.calcular_score_final(
        texto_fornecedor="Organizador de gavetas branco",
        img_fornecedor=None,
        texto_anuncio="Organizador gavetas branco",
        img_anuncio=None,
    )

    assert score == pytest.approx(82.5)
    assert motor.ultimo_score_texto == pytest.approx(82.5)
    assert motor.ultimo_score_visual is None
    assert motor.ultimo_veto_tecnico is False


@pytest.mark.asyncio
async def test_motor_hibrido_aplica_veto_textual_e_clippa_em_zero(monkeypatch):
    motor = MotorHibrido()

    monkeypatch.setattr(motor, "_score_textual", lambda *_: 20.0)
    monkeypatch.setattr(motor, "_verificar_veto_tecnico", lambda *_: True)

    score = await motor.calcular_score_final(
        texto_fornecedor="Ventilador 110v",
        img_fornecedor=None,
        texto_anuncio="Ventilador 220v",
        img_anuncio=None,
    )

    assert score == 0.0
    assert motor.ultimo_veto_tecnico is True


@pytest.mark.asyncio
async def test_motor_hibrido_combina_texto_e_imagem_quando_disponiveis(monkeypatch):
    motor = MotorHibrido()

    monkeypatch.setattr(motor, "_score_textual", lambda *_: 50.0)
    monkeypatch.setattr(motor, "_verificar_veto_tecnico", lambda *_: False)

    class _FakeTimeout:
        def __init__(self, total=None):
            self.total = total

    class _FakeSession:
        def __init__(self, timeout=None):
            self.timeout = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

    fake_aiohttp = types.SimpleNamespace(ClientTimeout=_FakeTimeout, ClientSession=_FakeSession)
    monkeypatch.setitem(sys.modules, "aiohttp", fake_aiohttp)

    async def fake_obter_embedding_por_url(session, url):
        return np.array([1.0, 0.0], dtype=float)

    monkeypatch.setattr(motor, "_obter_embedding_por_url", fake_obter_embedding_por_url)

    score = await motor.calcular_score_final(
        texto_fornecedor="Organizador de gavetas branco",
        img_fornecedor="https://exemplo.com/fornecedor.jpg",
        texto_anuncio="Organizador de gavetas branco",
        img_anuncio="https://exemplo.com/anuncio.jpg",
    )

    assert score == pytest.approx(80.0)
    assert motor.ultimo_score_texto == pytest.approx(50.0)
    assert motor.ultimo_score_visual == pytest.approx(100.0)
    assert motor.ultimo_veto_tecnico is False


@pytest.mark.asyncio
async def test_pareador_produtos_usa_motor_hibrido_e_preserva_scores(monkeypatch):
    pareador = PareadorProdutos(score_minimo=70)

    class FakeMotor:
        ultimo_score_texto = 73.0
        ultimo_score_visual = 91.0
        ultimo_veto_tecnico = False

        async def calcular_score_final(
            self, texto_fornecedor, img_fornecedor, texto_anuncio, img_anuncio
        ):
            return 88.4

    fake_motor = FakeMotor()
    monkeypatch.setattr(pareador, "_obter_motor_hibrido", lambda: fake_motor)

    produto_fornecedor = ProdutoFornecedor(
        codigo="FOR-001",
        titulo="Organizador de gavetas branco",
        preco_custo=15.0,
        url_imagem="https://exemplo.com/fornecedor.jpg",
    )
    produto_marketplace = ProdutoMarketplace(
        item_id="MP-001",
        titulo="Organizador de gavetas branco",
        preco_venda=39.9,
        vendas_totais=10,
        estoque_disponivel=5,
        url_imagem="https://exemplo.com/anuncio.jpg",
    )

    match = await pareador.criar_match_candidate_async(produto_fornecedor, produto_marketplace)

    assert match.score_final == pytest.approx(88.4)
    assert match.score_textual == pytest.approx(73.0)
    assert match.score_visual == pytest.approx(91.0)
    assert match.score_dna_tecnico is None or match.score_dna_tecnico >= 0


@pytest.mark.asyncio
async def test_pareador_produtos_faz_fallback_para_texto_quando_motor_indisponivel(monkeypatch):
    pareador = PareadorProdutos(score_minimo=70)
    monkeypatch.setattr(pareador, "_obter_motor_hibrido", lambda: None)
    monkeypatch.setattr(pareador, "calcular_similaridade_textual", lambda *_: 64.0)
    monkeypatch.setattr(pareador, "calcular_score_dna_tecnico", lambda *_: 0.0)

    produto_fornecedor = ProdutoFornecedor(
        codigo="FOR-002",
        titulo="Suporte articulado para TV",
        preco_custo=50.0,
    )
    produto_marketplace = ProdutoMarketplace(
        item_id="MP-002",
        titulo="Suporte articulado para televisão",
        preco_venda=129.9,
        vendas_totais=4,
        estoque_disponivel=2,
    )

    match = await pareador.criar_match_candidate_async(produto_fornecedor, produto_marketplace)

    assert match.score_final == pytest.approx(64.0)
    assert match.score_textual == pytest.approx(64.0)
    assert match.score_visual is None
