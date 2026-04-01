#!/usr/bin/env python3
from __future__ import annotations
import sys
from pathlib import Path
from datetime import datetime
import json

ROOT_DIR = Path(__file__).resolve().parents[1]
DADOS_DIR = ROOT_DIR / "dados"
CONSOLIDADO_DIR = DADOS_DIR / "consolidado"
UNIFICADO_DIR = DADOS_DIR / "unificado"
RELATORIOS_DIR = DADOS_DIR / "relatorios"


def count_lines(path: Path) -> int:
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as f:
            return sum(1 for _ in f)
    except Exception:
        return -1


def head(path: Path, n: int = 5) -> list[str]:
    out = []
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f):
                out.append(line.rstrip("\n"))
                if i + 1 >= n:
                    break
    except Exception:
        pass
    return out


def main() -> int:
    try:
        # Evitar UnicodeEncodeError no Windows
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    data = datetime.now().strftime("%Y-%m-%d")

    p_consolidado = CONSOLIDADO_DIR / f"consolidado_{data}.csv"
    p_unificado = UNIFICADO_DIR / f"produtos_unificados_{data}.csv"
    p_duplicatas = RELATORIOS_DIR / f"duplicatas_{data}.csv"
    p_stats = RELATORIOS_DIR / f"estatisticas_{data}.json"
    p_stats_fallback = RELATORIOS_DIR / "estatisticas_consolidacao.json"

    arquivos = [
        ("CONSOLIDADO", p_consolidado),
        ("UNIFICADO", p_unificado),
        ("DUPLICATAS", p_duplicatas),
        ("STATS_JSON", p_stats if p_stats.exists() else p_stats_fallback),
    ]

    print("=== VALIDACAO PIPELINE ===")
    for nome, p in arquivos:
        if p.exists():
            mtime = datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            size = p.stat().st_size
            lines = count_lines(p) if p.suffix.lower() == ".csv" else "-"
            print(f"{nome}: OK | {p} | {size} bytes | mtime {mtime} | linhas {lines}")
        else:
            print(f"{nome}: MISSING | {p}")

    # Amostras
    for nome, p in [("CONSOLIDADO", p_consolidado), ("UNIFICADO", p_unificado), ("DUPLICATAS", p_duplicatas)]:
        if p.exists():
            print(f"\n-- HEAD {nome} --")
            for l in head(p, 5):
                print(l)

    # Estatisticas
    # Prioriza o arquivo de estatisticas agregadas
    alvo_stats = p_stats_fallback if p_stats_fallback.exists() else p_stats
    if alvo_stats.exists():
        try:
            raw = json.loads(alvo_stats.read_text(encoding="utf-8"))
            print("\n-- RESUMO ESTATISTICAS --")
            if isinstance(raw, dict):
                stats = raw
                chaves = [
                    "fornecedores_processados",
                    "produtos_consolidados",
                    "produtos_categorizados",
                    "produtos_indexados",
                    "tempo_total_segundos",
                ]
                for k in chaves:
                    v = stats.get(k)
                    print(f"{k}: {v}")

                ep = stats.get("estatisticas_produtos", {})
                print("\n-- ESTATISTICAS PRODUTOS --")
                for k in [
                    "total_produtos",
                    "com_ean",
                    "com_imagem",
                    "com_dimensoes",
                    "preco_medio",
                    "preco_minimo",
                    "preco_maximo",
                ]:
                    print(f"{k}: {ep.get(k)}")
            elif isinstance(raw, list):
                print(f"Arquivo contem lista de {len(raw)} itens (detalhes brutos de produtos)")
            else:
                print("Formato de estatisticas nao reconhecido.")
        except Exception as e:
            print(f"Falha ao ler stats json: {e}")

    print("\nChecklist basico:\n- Pastas padronizadas OK\n- Arquivos do dia presentes OK/MISSING\n- Duplicatas exportadas OK/MISSING\n- Estatisticas geradas OK/MISSING\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
