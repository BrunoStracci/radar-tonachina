#!/usr/bin/env python3
from __future__ import annotations
import sys
from pathlib import Path
from datetime import datetime

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.consolidar_modulo02 import (
    consolidar_saida_modulo02,
    localizar_arquivos_recente_por_fornecedor,
)
from modulo03_inteligencia_marketplace.services.pipeline_consolidacao import (
    PipelineConsolidacao,
)

UNIFICADO_DIR = ROOT_DIR / "dados" / "unificado"
RELATORIOS_DIR = ROOT_DIR / "dados" / "relatorios"


def executar_pipeline() -> tuple[Path, Path]:
    data = datetime.now().strftime("%Y-%m-%d")

    consolidado_path = consolidar_saida_modulo02()

    arquivos_fornecedores = localizar_arquivos_recente_por_fornecedor()
    entradas = []
    for fornecedor, caminho in arquivos_fornecedores.items():
        if fornecedor in {"emilar", "clink", "zeinimport"}:
            entradas.append((caminho, fornecedor))
        # PDFs entram via mapeadores específicos quando suportados

    pipeline = PipelineConsolidacao.criar_com_caminhos_padrao()
    pipeline.processar_fornecedores(arquivos=entradas, categorizar=True, indexar=True)

    UNIFICADO_DIR.mkdir(parents=True, exist_ok=True)
    csv_unificado = UNIFICADO_DIR / f"produtos_unificados_{data}.csv"
    stats_json = RELATORIOS_DIR / f"estatisticas_{data}.json"
    pipeline.exportar_resultados(caminho_json=stats_json, caminho_csv=csv_unificado)

    # Exporta duplicatas detectadas
    RELATORIOS_DIR.mkdir(parents=True, exist_ok=True)
    csv_duplicatas = RELATORIOS_DIR / f"duplicatas_{data}.csv"
    try:
        pipeline.consolidador.exportar_duplicatas_csv(csv_duplicatas)
    except Exception:
        pass

    return consolidado_path, csv_unificado


def main() -> int:
    consolidado_path, csv_unificado = executar_pipeline()
    print(str(consolidado_path))
    print(str(csv_unificado))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
