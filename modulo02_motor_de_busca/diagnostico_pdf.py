"""Diagnóstico de catálogos PDF.

Analisa um PDF e imprime:
  - Total de páginas e tamanho
  - Cobertura de texto por página (amostra)
  - Rota que seria escolhida (Camada 1/2/3)
  - Amostra de texto extraído (primeiras 3 páginas com conteúdo)
  - Estimativa de custo Gemini Flash

Uso:
  python diagnostico_pdf.py <caminho_do_pdf>
  python diagnostico_pdf.py C:/Downloads/BMAX-Catalogo.pdf
"""

import sys
import io
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from modulo01_configuracoes.taxas_e_limites_pdf_2026 import regras_pdf


def _barra(valor: float, largura: int = 20) -> str:
    preenchido = int(valor * largura)
    return "[" + "#" * preenchido + "-" * (largura - preenchido) + f"] {valor:.0%}"


def diagnosticar(pdf_path: Path) -> None:
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        print(f"ERRO: arquivo não encontrado: {pdf_path}")
        sys.exit(1)

    tamanho_mb = pdf_path.stat().st_size / 1_048_576
    print(f"\n{'='*60}")
    print(f"  DIAGNÓSTICO PDF: {pdf_path.name}")
    print(f"{'='*60}")
    print(f"  Tamanho : {tamanho_mb:.1f} MB")

    # -------------------------------------------------------------------------
    # Abre com pymupdf para contar páginas e renderizar amostra
    # -------------------------------------------------------------------------
    try:
        import fitz
    except ImportError:
        print("\n  ERRO: pymupdf não instalado. Execute: pip install pymupdf")
        sys.exit(1)

    doc = fitz.open(str(pdf_path))
    total = len(doc)
    print(f"  Páginas : {total}")

    # -------------------------------------------------------------------------
    # Verifica pdfplumber para cobertura de texto
    # -------------------------------------------------------------------------
    try:
        import pdfplumber
        _tem_pdfplumber = True
    except ImportError:
        _tem_pdfplumber = False
        print("\n  AVISO: pdfplumber não instalado — cobertura de texto não disponível")

    print(f"\n  Threshold Camada 1 (texto): {regras_pdf.COBERTURA_TEXTO_MINIMA:.0%}")
    print(f"  DPI render (Vision API)   : {regras_pdf.PAGINA_DPI}")
    print(f"  Modelo Vision             : {regras_pdf.GEMINI_MODEL}")

    # -------------------------------------------------------------------------
    # Analisa primeiras páginas (até 10 ou total, o que for menor)
    # -------------------------------------------------------------------------
    amostras_max = min(10, total)
    paginas_imagem = 0
    paginas_texto = 0
    coberturas = []

    print(f"\n  {'Página':<8} {'Cobertura':<28} {'Rota'}")
    print(f"  {'-'*7} {'-'*28} {'-'*20}")

    for i in range(amostras_max):
        cobertura = 0.0
        if _tem_pdfplumber:
            try:
                with pdfplumber.open(str(pdf_path)) as pdf_pl:
                    if i < len(pdf_pl.pages):
                        page = pdf_pl.pages[i]
                        texto = page.extract_text() or ""
                        chars = len(texto.strip())
                        area = (page.width or 595) * (page.height or 842)
                        cobertura = min(chars / max(area * 0.015, 1), 1.0)
            except Exception:
                pass

        coberturas.append(cobertura)
        if cobertura >= regras_pdf.COBERTURA_TEXTO_MINIMA:
            rota = "Camada 1 (texto)"
            paginas_texto += 1
        else:
            rota = "Camada 2 (Vision API)"
            paginas_imagem += 1

        print(f"  {i+1:<8} {_barra(cobertura):<28} {rota}")

    # -------------------------------------------------------------------------
    # Amostra de texto extraído (primeiras 3 páginas com conteúdo)
    # -------------------------------------------------------------------------
    if _tem_pdfplumber:
        print(f"\n  {'='*60}")
        print(f"  AMOSTRA DE TEXTO EXTRAÍDO (primeiras páginas com conteúdo)")
        print(f"  {'='*60}")
        amostras_exibidas = 0
        try:
            with pdfplumber.open(str(pdf_path)) as pdf_pl:
                for i in range(min(total, 20)):
                    if amostras_exibidas >= 3:
                        break
                    page = pdf_pl.pages[i]
                    texto = (page.extract_text() or "").strip()
                    if len(texto) < 30:
                        continue
                    print(f"  --- Pagina {i+1} ---")
                    print(
                        "\n".join(
                            f"  {linha}" for linha in texto[:500].split("\n")
                        )
                    )
                    amostras_exibidas += 1
        except Exception as e:
            print(f"  (Erro ao extrair amostra: {e})")

    # -------------------------------------------------------------------------
    # Estimativa de custo
    # -------------------------------------------------------------------------
    paginas_restantes = total - amostras_max
    paginas_imagem_total = paginas_imagem + max(0, paginas_restantes)
    custo_usd = paginas_imagem_total * 0.001
    custo_brl = custo_usd * 5.7

    print(f"\n  {'='*60}")
    print(f"  ESTIMATIVA")
    print(f"  {'='*60}")
    print(f"  Paginas analisadas   : {amostras_max}/{total}")
    print(f"  Paginas -> Camada 1   : {paginas_texto} (texto direto, gratis)")
    print(f"  Paginas -> Camada 2   : {paginas_imagem} (Vision API)")
    if total > amostras_max:
        print(f"  Restantes (estimado) : {paginas_restantes} -> C2 (assumindo imagem)")
    print(f"  Custo estimado total : ~US$ {custo_usd:.3f} / ~R$ {custo_brl:.2f}")
    print(f"  (Gemini Flash ~US$0,001/página)")

    # -------------------------------------------------------------------------
    # Verifica dependências
    # -------------------------------------------------------------------------
    print(f"\n  {'='*60}")
    print(f"  DEPENDÊNCIAS")
    print(f"  {'='*60}")

    deps = {
        "pdfplumber": _tem_pdfplumber,
        "pymupdf (fitz)": True,
        "google-generativeai": _check_import("google.generativeai"),
        "easyocr": _check_import("easyocr"),
        "Pillow (PIL)": _check_import("PIL"),
    }
    for lib, ok in deps.items():
        status = "[OK] instalado" if ok else "[X] ausente"
        print(f"  {lib:<25} {status}")

    if not deps["google-generativeai"]:
        print("\n  INSTALAR: pip install google-generativeai Pillow")
    if not deps["easyocr"]:
        print("  INSTALAR: pip install easyocr")

    print(f"\n  {'='*60}\n")
    doc.close()


def _check_import(modulo: str) -> bool:
    try:
        __import__(modulo)
        return True
    except ImportError:
        return False


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python diagnostico_pdf.py <caminho_do_pdf>")
        print("Ex : python diagnostico_pdf.py C:/Downloads/BMAX-Catalogo.pdf")
        sys.exit(1)
    diagnosticar(Path(sys.argv[1]))
