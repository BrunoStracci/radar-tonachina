"""
Testes End-to-End (E2E) - Fase 9.1

Testes de fluxo completo do sistema:
1. Fornecedor → Consolidação → Categorização → Exportação
2. Fluxo de arbitragem com dados simulados
3. API completa com autenticação

Estes testes verificam o sistema como um todo, não componentes isolados.
"""

import pytest
import tempfile
import json
import csv
import time
from pathlib import Path

# Configuração de teste E2E
pytestmark = [pytest.mark.fase9, pytest.mark.e2e, pytest.mark.slow]  # Estes testes são lentos


@pytest.fixture(scope="module")
def dados_teste_e2e():
    """
    Fixture que cria dados de teste realistas para E2E

    Retorna:
        dict: Caminhos para arquivos CSV de teste
    """
    temp_dir = Path(tempfile.mkdtemp(prefix="e2e_test_"))

    # CSV do fornecedor Emilar (simulado)
    csv_emilar = temp_dir / "emilar_produtos.csv"
    with open(csv_emilar, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["codigo", "titulo", "preco", "ean", "estoque", "url_imagem"])
        writer.writerow(
            [
                "EML001",
                "Smartphone Samsung Galaxy A54 128GB Preto",
                "1299.00",
                "7892509115214",
                "50",
                "https://example.com/a54.jpg",
            ]
        )
        writer.writerow(
            [
                "EML002",
                "Fone de Ouvido Bluetooth JBL Tune 510",
                "199.00",
                "7892509115215",
                "100",
                "https://example.com/jbl510.jpg",
            ]
        )
        writer.writerow(
            [
                "EML003",
                "Notebook Dell Inspiron 15 3000 i5 8GB",
                "2899.00",
                "7892509115216",
                "30",
                "https://example.com/dell15.jpg",
            ]
        )
        writer.writerow(
            [
                "EML004",
                "Mouse Logitech MX Master 3S",
                "499.00",
                "7892509115217",
                "80",
                "https://example.com/mxmaster.jpg",
            ]
        )
        writer.writerow(
            [
                "EML005",
                "Teclado Mecânico Redragon Kumara K552",
                "249.00",
                "7892509115218",
                "60",
                "https://example.com/kumara.jpg",
            ]
        )

    # CSV do fornecedor Clink (simulado)
    csv_clink = temp_dir / "clink_produtos.csv"
    with open(csv_clink, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["sku", "nome", "valor", "codigo_barras", "qtd", "imagem_url"])
        writer.writerow(
            [
                "CLK001",
                "Celular Samsung Galaxy A54 128GB",
                "1249.00",
                "7892509115214",
                "45",
                "https://example.com/a54_clk.jpg",
            ]
        )
        writer.writerow(
            [
                "CLK002",
                "Headphone JBL Tune 510BT Wireless",
                "189.00",
                "7892509115215",
                "90",
                "https://example.com/jbl510_clk.jpg",
            ]
        )
        writer.writerow(
            [
                "CLK003",
                "Laptop Dell Inspiron 15 Intel i5",
                "2799.00",
                "7892509115216",
                "25",
                "https://example.com/dell15_clk.jpg",
            ]
        )
        writer.writerow(
            [
                "CLK006",
                "Webcam Logitech C920 HD Pro",
                "399.00",
                "7892509115219",
                "70",
                "https://example.com/c920.jpg",
            ]
        )
        writer.writerow(
            [
                "CLK007",
                "Monitor LG 24 Full HD IPS",
                "899.00",
                "7892509115220",
                "40",
                "https://example.com/lg24.jpg",
            ]
        )

    yield {"temp_dir": temp_dir, "emilar": csv_emilar, "clink": csv_clink}

    # Cleanup
    import shutil

    if temp_dir.exists():
        shutil.rmtree(temp_dir)


class TestE2EFluxoCompleto:
    """
    Teste E2E: Fluxo completo do sistema

    Fornecedor → Consolidação → Categorização → Exportação
    """

    def test_e2e_fluxo_completo(self, dados_teste_e2e, temp_auth_file):
        """
        Testa o fluxo completo de ponta a ponta

        Etapas:
        1. Carrega CSVs de fornecedores
        2. Consolida produtos (identifica duplicados)
        3. Categoriza automaticamente com ML
        4. Indexa no database vetorial
        5. Realiza busca semântica
        6. Exporta resultados
        """
        from modulo03_inteligencia_marketplace.services.pipeline_consolidacao import (
            PipelineConsolidacao,
        )
        from modulo03_inteligencia_marketplace.adapters.database.simple_auth import SimpleAuth

        # Inicializa auth
        SimpleAuth(auth_file=temp_auth_file)

        # ETAPA 1: Inicializa pipeline
        print("\n[E2E] Etapa 1: Inicializando pipeline...")
        pipeline = PipelineConsolidacao(
            caminho_categorias_shopee=Path("dados/categorias/shopee_categorias_COMPLETO.json"),
            caminho_categorias_ml=Path("dados/categorias/ml_categorias_completo.json"),
            caminho_db_vetorial=Path(tempfile.mkdtemp()),
            usar_clip=False,  # Desabilita CLIP para teste mais rápido
        )

        # ETAPA 2: Processa fornecedores
        print("[E2E] Etapa 2: Processando fornecedores...")
        arquivos = [(dados_teste_e2e["emilar"], "emilar"), (dados_teste_e2e["clink"], "clink")]

        stats = pipeline.processar_fornecedores(
            arquivos=arquivos, categorizar=True, indexar=True, usar_imagem_categorizacao=False
        )

        # Validações do processamento
        assert stats["produtos_consolidados"] > 0, "Deve consolidar produtos"
        assert stats["produtos_categorizados"] > 0, "Deve categorizar produtos"
        assert stats["produtos_indexados"] > 0, "Deve indexar produtos"

        print(f"[E2E] ✓ Consolidados: {stats['produtos_consolidados']}")
        print(f"[E2E] ✓ Categorizados: {stats['produtos_categorizados']}")
        print(f"[E2E] ✓ Indexados: {stats['produtos_indexados']}")

        # ETAPA 3: Verifica categorização
        print("[E2E] Etapa 3: Verificando categorização...")
        produtos_com_categoria = [
            p
            for p in pipeline.consolidador.produtos_unificados
            if p.categorizacao and p.categorizacao.categoria_shopee
        ]

        taxa_categorizacao = len(produtos_com_categoria) / len(
            pipeline.consolidador.produtos_unificados
        )
        assert taxa_categorizacao >= 0.8, f"Taxa de categorização baixa: {taxa_categorizacao:.1%}"

        print(f"[E2E] ✓ Taxa de categorização: {taxa_categorizacao:.1%}")

        # ETAPA 4: Busca semântica
        print("[E2E] Etapa 4: Testando busca semântica...")
        resultados = pipeline.db_vetorial.buscar_por_texto(
            query_texto="smartphone samsung",
            modelo_embedding=pipeline.categorizador.modelo_texto,
            n_resultados=5,
        )

        assert len(resultados) > 0, "Busca deve retornar resultados"
        assert all("similaridade" in r for r in resultados), "Resultados devem ter score"

        print(f"[E2E] ✓ Busca retornou {len(resultados)} resultados")

        # ETAPA 5: Exporta resultados
        print("[E2E] Etapa 5: Exportando resultados...")
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json_path = Path(f.name)

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            csv_path = Path(f.name)

        pipeline.exportar_resultados(caminho_json=json_path, caminho_csv=csv_path)

        # Valida exportação
        assert json_path.exists(), "JSON deve ser criado"
        assert csv_path.exists(), "CSV deve ser criado"

        with open(json_path) as f:
            dados_exportados = json.load(f)

        assert len(dados_exportados) > 0, "Exportação deve ter dados"

        print(f"[E2E] ✓ Exportados {len(dados_exportados)} produtos")

        # ETAPA 6: Estatísticas finais
        print("[E2E] Etapa 6: Estatísticas finais...")
        stats_finais = {
            "tempo_total_segundos": stats["tempo_total_segundos"],
            "produtos_por_segundo": stats["produtos_consolidados"]
            / max(stats["tempo_total_segundos"], 0.1),
            "taxa_categorizacao": taxa_categorizacao,
            "taxa_sucesso": stats["taxa_sucesso"],
        }

        print("\n[E2E] === RESULTADO FINAL ===")
        print(f"[E2E] Tempo total: {stats_finais['tempo_total_segundos']:.1f}s")
        print(f"[E2E] Produtos/segundo: {stats_finais['produtos_por_segundo']:.1f}")
        print(f"[E2E] Taxa de sucesso: {stats_finais['taxa_sucesso']:.1f}%")

        # Cleanup
        json_path.unlink(missing_ok=True)
        csv_path.unlink(missing_ok=True)


class TestE2EArbitragem:
    """
    Teste E2E: Fluxo de arbitragem completo
    """

    def test_e2e_arbitragem_fluxo(self, dados_teste_e2e):
        """
        Testa fluxo de arbitragem:
        1. Consolida fornecedores
        2. Simula dados de marketplace
        3. Encontra oportunidades
        4. Calcula margens
        """
        from modulo03_inteligencia_marketplace.services.pipeline_consolidacao import (
            PipelineConsolidacao,
        )
        from modulo03_inteligencia_marketplace.core.classificadores import ClassificadorOportunidade

        print("\n[E2E-Arbitragem] Iniciando fluxo...")

        # Setup
        pipeline = PipelineConsolidacao(
            caminho_categorias_shopee=Path("dados/categorias/shopee_categorias_COMPLETO.json"),
            caminho_categorias_ml=Path("dados/categorias/ml_categorias_completo.json"),
            caminho_db_vetorial=Path(tempfile.mkdtemp()),
            usar_clip=False,
        )

        # Consolida
        arquivos = [(dados_teste_e2e["emilar"], "emilar"), (dados_teste_e2e["clink"], "clink")]

        _stats = pipeline.processar_fornecedores(  # noqa: F841
            arquivos=arquivos, categorizar=True, indexar=True
        )

        # Simula produtos do marketplace
        produtos_marketplace = [
            {"titulo": "Smartphone Samsung Galaxy A54", "preco": 1899.00, "categoria": "Celulares"},
            {"titulo": "Fone JBL Bluetooth", "preco": 299.00, "categoria": "Eletrônicos"},
            {"titulo": "Notebook Dell i5", "preco": 3499.00, "categoria": "Informática"},
        ]

        # Analisa oportunidades
        _classificador = ClassificadorOportunidade()  # noqa: F841
        oportunidades = []

        for produto_mp in produtos_marketplace:
            # Busca matches
            matches = pipeline.db_vetorial.buscar_por_texto(
                query_texto=produto_mp["titulo"],
                modelo_embedding=pipeline.categorizador.modelo_texto,
                n_resultados=3,
            )

            for match in matches:
                preco_fornecedor = match["metadados"].get("preco", 0)
                preco_marketplace = produto_mp["preco"]

                if preco_fornecedor > 0:
                    margem = ((preco_marketplace - preco_fornecedor) / preco_marketplace) * 100

                    if margem >= 15:  # Margem mínima de 15%
                        oportunidade = {
                            "titulo_marketplace": produto_mp["titulo"],
                            "titulo_fornecedor": match["metadados"]["titulo"],
                            "fornecedor": match["metadados"]["fornecedor"],
                            "preco_marketplace": preco_marketplace,
                            "preco_fornecedor": preco_fornecedor,
                            "margem_percentual": round(margem, 2),
                            "similaridade": round(match["similaridade"], 2),
                        }
                        oportunidades.append(oportunidade)

        # Validações
        assert len(oportunidades) > 0, "Deve encontrar oportunidades"
        assert all(
            o["margem_percentual"] >= 15 for o in oportunidades
        ), "Todas devem ter margem >= 15%"

        print(f"[E2E-Arbitragem] ✓ Encontradas {len(oportunidades)} oportunidades")
        print(
            f"[E2E-Arbitragem] ✓ Margem média: {sum(o['margem_percentual'] for o in oportunidades) / len(oportunidades):.1f}%"
        )


class TestE2EAPICompleta:
    """
    Teste E2E: API completa com autenticação
    """

    def test_e2e_api_fluxo_completo(self, api_client, temp_auth_file):
        """
        Testa fluxo completo via API:
        1. Login
        2. Consolidação
        3. Listagem de produtos
        4. Busca
        5. Matching
        """
        from modulo03_inteligencia_marketplace.adapters.database.simple_auth import SimpleAuth

        print("\n[E2E-API] Iniciando fluxo API...")

        # Setup auth
        SimpleAuth(auth_file=temp_auth_file)

        # ETAPA 1: Login
        print("[E2E-API] Etapa 1: Login...")
        response = api_client.post(
            "/auth/login", params={"username": "admin", "password": "admin123"}
        )
        assert response.status_code == 200
        token = response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("[E2E-API] ✓ Login realizado")

        # ETAPA 2: Health check
        print("[E2E-API] Etapa 2: Health check...")
        response = api_client.get("/health")
        assert response.status_code == 200
        health = response.json()
        assert health["status"] in ["healthy", "degraded"]
        print("[E2E-API] ✓ API saudável")

        # ETAPA 3: Verifica endpoints protegidos
        print("[E2E-API] Etapa 3: Testando endpoints...")

        # Lista produtos (pode estar vazio inicialmente)
        response = api_client.get("/produtos", headers=headers)
        assert response.status_code == 200
        produtos = response.json()
        print(f"[E2E-API] ✓ /produtos retornou {len(produtos)} itens")

        # Lista categorias
        response = api_client.get("/categorias/shopee")
        assert response.status_code == 200
        cats = response.json()
        assert cats["total_categorias"] > 0
        print(f"[E2E-API] ✓ /categorias retornou {cats['total_categorias']} categorias")

        # Estatísticas
        response = api_client.get("/estatisticas", headers=headers)
        assert response.status_code == 200
        _stats = response.json()  # noqa: F841
        print("[E2E-API] ✓ /estatisticas retornou dados")

        print("\n[E2E-API] === FLUXO API COMPLETO ===")
        print("[E2E-API] ✓ Autenticação funcional")
        print("[E2E-API] ✓ Health check respondendo")
        print("[E2E-API] ✓ Endpoints protegidos acessíveis")
        print("[E2E-API] ✓ API integrada e operacional")


class TestE2EPerformance:
    """
    Testes de performance E2E
    """

    def test_e2e_performance_consolidacao(self, dados_teste_e2e):
        """
        Mede performance da consolidação
        """
        from modulo03_inteligencia_marketplace.services.pipeline_consolidacao import (
            PipelineConsolidacao,
        )

        pipeline = PipelineConsolidacao(
            caminho_categorias_shopee=Path("dados/categorias/shopee_categorias_COMPLETO.json"),
            caminho_categorias_ml=Path("dados/categorias/ml_categorias_completo.json"),
            caminho_db_vetorial=Path(tempfile.mkdtemp()),
            usar_clip=False,
        )

        arquivos = [(dados_teste_e2e["emilar"], "emilar"), (dados_teste_e2e["clink"], "clink")]

        inicio = time.time()

        stats = pipeline.processar_fornecedores(arquivos=arquivos, categorizar=True, indexar=True)

        tempo_total = time.time() - inicio
        produtos_por_segundo = stats["produtos_consolidados"] / tempo_total

        print(f"\n[E2E-Performance] Tempo: {tempo_total:.1f}s")
        print(f"[E2E-Performance] Produtos/segundo: {produtos_por_segundo:.1f}")

        # Assertivas de performance
        assert tempo_total < 60, f"Consolidação muito lenta: {tempo_total:.1f}s"
        assert produtos_por_segundo > 0.5, f"Throughput baixo: {produtos_por_segundo:.1f} prod/s"


# ==================== MARKERS ====================

# Evita rodar E2E em execuções rápidas de CI
pytestmark = [pytest.mark.fase9, pytest.mark.e2e, pytest.mark.slow]
