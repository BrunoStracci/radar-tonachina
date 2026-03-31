"""Script simples para consolidar fornecedores sem caracteres especiais"""
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.services.pipeline_consolidacao import PipelineConsolidacao

print("INICIANDO CONSOLIDACAO...")
print("="*60)

# Cria pipeline
pipeline = PipelineConsolidacao.criar_com_caminhos_padrao(usar_clip=False)

# Arquivos a processar
arquivos = [
    (ROOT_DIR / "modulo02_motor_de_busca/dados/planilhas/emilar/fornecedor_emilar_2026-01-26.csv", "emilar"),
    (ROOT_DIR / "modulo02_motor_de_busca/dados/planilhas/clink/fornecedor_clink_2025-12-30.csv", "clink"),
    (ROOT_DIR / "modulo02_motor_de_busca/dados/planilhas/zeinimport/fornecedor_zeinimport_2025-12-27.csv", "zeinimport"),
    (ROOT_DIR / "modulo02_motor_de_busca/dados/planilhas/utimix/fornecedor_utimix_2026-03-31_102042.csv", "utimix"),
]

# Filtra apenas arquivos existentes
arquivos_existentes = [(p, f) for p, f in arquivos if p.exists()]
print(f"Arquivos encontrados: {len(arquivos_existentes)}")
for p, f in arquivos_existentes:
    print(f"  - {f}: {p}")

if arquivos_existentes:
    # Processa
    stats = pipeline.processar_fornecedores(arquivos_existentes, categorizar=True, indexar=True)
    
    # Exporta
    pipeline.exportar_resultados(
        caminho_json=ROOT_DIR / "dados/produtos_unificados.json",
        caminho_csv=ROOT_DIR / "dados/produtos_unificados.csv"
    )
    
    # Relatorio
    print("\n" + "="*60)
    print("CONSOLIDACAO CONCLUIDA!")
    print(f"Produtos consolidados: {stats['produtos_consolidados']}")
    print(f"Produtos categorizados: {stats['produtos_categorizados']}")
    print(f"Produtos indexados: {stats['produtos_indexados']}")
    print(f"Tempo: {stats['tempo_total_segundos']:.1f}s")
else:
    print("Nenhum arquivo encontrado!")
