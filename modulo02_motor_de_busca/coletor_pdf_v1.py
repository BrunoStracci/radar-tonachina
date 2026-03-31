"""Coletor de Catálogos PDF v1 — Pipeline de Rota Inteligente.

3 camadas de extração, roteadas automaticamente por tipo de PDF:
  Camada 1 — pdfplumber    → PDFs digitais (texto >= 70%)
  Camada 2 — Gemini Flash  → PDFs escaneados/imagem (< 70% texto)
  Camada 3 — EasyOCR       → Fallback local quando API falha

Saída: ProdutoPDF (mesmo contrato que ProdutoClink/ProdutoEmilar) → SQLite + CSV.
"""

import csv
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
import time
from dataclasses import dataclass, asdict, field
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from modulo01_configuracoes import log
from modulo01_configuracoes.taxas_e_limites_pdf_2026 import regras_pdf

try:
    import pdfplumber
    _PDFPLUMBER_OK = True
except ImportError:
    _PDFPLUMBER_OK = False

try:
    import fitz  # pymupdf
    _FITZ_OK = True
except ImportError:
    _FITZ_OK = False

try:
    import google.generativeai as genai
    _GENAI_OK = True
except ImportError:
    _GENAI_OK = False

try:
    import easyocr
    _EASYOCR_OK = True
except ImportError:
    _EASYOCR_OK = False


# =============================================================================
# DATACLASS DE PRODUTO
# =============================================================================

@dataclass
class ProdutoPDF:
    """Produto extraído de catálogo PDF — mesmo contrato que ProdutoClink/ProdutoEmilar."""

    # Identificação
    fornecedor: str = ""
    codigo_produto: str = ""     # MPN / código de fábrica
    titulo: str = ""
    ean13: str = ""

    # Preços e Quantidades
    valor_unitario: float = 0.0
    valor_caixa: float = 0.0
    qtd_minima: int = 0

    # Atributos (preenchidos quando disponíveis no catálogo)
    cor: str = ""
    material: str = ""
    categoria: str = ""
    descricao_completa: str = ""
    url_imagem: str = ""

    # Controle do pipeline PDF
    pagina_origem: int = 0
    metodo_extracao: str = ""    # "texto" | "vision_api" | "ocr"
    confianca: float = 1.0
    revisar_manual: bool = False
    hash_pagina: str = ""        # chave primária do cache

    def to_dict(self) -> Dict[str, str]:
        d = asdict(self)
        return {k: str(v) for k, v in d.items()}

    @classmethod
    def from_dict(cls, data: Dict) -> "ProdutoPDF":
        return cls(
            fornecedor=data.get("fornecedor", ""),
            codigo_produto=data.get("codigo_produto", ""),
            titulo=data.get("titulo", ""),
            ean13=data.get("ean13", ""),
            valor_unitario=float(data.get("valor_unitario") or 0),
            valor_caixa=float(data.get("valor_caixa") or 0),
            qtd_minima=int(float(data.get("qtd_minima") or 0)),
            cor=data.get("cor", ""),
            material=data.get("material", ""),
            categoria=data.get("categoria", ""),
            descricao_completa=data.get("descricao_completa", ""),
            url_imagem=data.get("url_imagem", ""),
            pagina_origem=int(float(data.get("pagina_origem") or 0)),
            metodo_extracao=data.get("metodo_extracao", ""),
            confianca=float(data.get("confianca") or 0),
            revisar_manual=str(data.get("revisar_manual", "False")).lower() == "true",
            hash_pagina=data.get("hash_pagina", ""),
        )


# =============================================================================
# CACHE SQLite
# =============================================================================

class PDFCacheStore:
    """Cache SQLite para produtos extraídos de PDFs."""

    _CAMPOS = [
        "hash_pagina", "fornecedor", "codigo_produto", "titulo", "ean13",
        "valor_unitario", "valor_caixa", "qtd_minima", "cor", "material",
        "categoria", "descricao_completa", "url_imagem", "pagina_origem",
        "metodo_extracao", "confianca", "revisar_manual",
        "data_coleta",
    ]

    def __init__(self, db_path: Path = None) -> None:
        if db_path is None:
            db_path = ROOT_DIR / "dados" / "cache" / "cache_pdf.db"
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        outros = [c for c in self._CAMPOS if c != "hash_pagina"]
        field_sql = ", ".join([f'"{c}" TEXT' for c in outros])
        self.conn.execute(
            f"CREATE TABLE IF NOT EXISTS produtos "
            f"(hash_pagina TEXT PRIMARY KEY, {field_sql})"
        )
        existing = {r[1] for r in self.conn.execute("PRAGMA table_info(produtos)").fetchall()}
        for col in self._CAMPOS:
            if col not in existing:
                self.conn.execute(f'ALTER TABLE produtos ADD COLUMN "{col}" TEXT')
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_fornecedor ON produtos(fornecedor)"
        )
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_revisar ON produtos(revisar_manual)"
        )
        self.conn.commit()

    def upsert(self, produto: ProdutoPDF) -> None:
        data = produto.to_dict()
        data["data_coleta"] = datetime.now().isoformat()
        cols = [c for c in self._CAMPOS if c in data] + ["data_coleta"]
        cols = list(dict.fromkeys(cols))
        placeholders = ", ".join(["?" for _ in cols])
        quoted = ", ".join([f'"{c}"' for c in cols])
        updates = ", ".join([f'"{c}" = excluded."{c}"' for c in cols if c != "hash_pagina"])
        self.conn.execute(
            f"INSERT INTO produtos ({quoted}) VALUES ({placeholders}) "
            f"ON CONFLICT(hash_pagina) DO UPDATE SET {updates}",
            tuple(data.get(c, "") for c in cols),
        )

    def commit(self) -> None:
        self.conn.commit()

    def exists(self, hash_pagina: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM produtos WHERE hash_pagina = ?", (hash_pagina,)
        ).fetchone()
        return row is not None

    def iter_records(self, fornecedor: str = None) -> Iterable[ProdutoPDF]:
        query = "SELECT * FROM produtos"
        params: tuple = ()
        if fornecedor:
            query += " WHERE fornecedor = ?"
            params = (fornecedor,)
        for row in self.conn.execute(query, params).fetchall():
            yield ProdutoPDF.from_dict({k: row[k] for k in row.keys()})

    def close(self) -> None:
        self.conn.close()

    def exportar_csv(self, caminho: Path, fornecedor: str = None) -> int:
        produtos = list(self.iter_records(fornecedor))
        if not produtos:
            return 0
        with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=list(produtos[0].to_dict().keys()))
            writer.writeheader()
            for p in produtos:
                writer.writerow(p.to_dict())
        return len(produtos)


# =============================================================================
# PERFIS DE FORNECEDOR (calibração de regex por supplier)
# =============================================================================

@dataclass
class PerfilFornecedor:
    nome: str
    regex_codigo: str = r"\b([A-Z]{2,6}[-_]?\d{3,8}[A-Z0-9]*)\b"
    regex_ean: str = r"\b(\d{13})\b"
    regex_preco: str = r"R?\$?\s*(\d{1,4}[.,]\d{2})"
    regex_qtd: str = r"(?:caixa|cx|pack|kit)\s*(?:c/|com\s*)?\s*(\d+)"
    colunas_tabela: Dict[str, str] = field(default_factory=dict)
    secoes_ignorar: List[str] = field(default_factory=list)


PERFIS: Dict[str, PerfilFornecedor] = {
    "generico": PerfilFornecedor(nome="generico"),
    "bmax": PerfilFornecedor(
        nome="bmax",
        regex_codigo=r"\b(B[A-Z0-9]{2,3}[-_]?\d{3,6}[A-Z0-9]*)\b",
        secoes_ignorar=["ÍNDICE", "CONTATO", "SOBRE NÓS"],
    ),
}


# =============================================================================
# UTILITÁRIOS INTERNOS
# =============================================================================

def _hash_pagina(pdf_path: Path, num_pagina: int, idx_produto: int = 0) -> str:
    chave = f"{pdf_path.stem}|p{num_pagina}|i{idx_produto}"
    return hashlib.md5(chave.encode()).hexdigest()


def _calcular_cobertura_texto(pagina) -> float:
    """Retorna fração de cobertura de texto da página (pdfplumber)."""
    try:
        texto = pagina.extract_text() or ""
        chars = len(texto.strip())
        area_pagina = (pagina.width or 595) * (pagina.height or 842)
        return min(chars / max(area_pagina * 0.015, 1), 1.0)
    except Exception:
        return 0.0


def _extrair_valor(texto: str, regex: str) -> float:
    m = re.search(regex, texto, re.IGNORECASE)
    if m:
        raw = m.group(1).replace(".", "").replace(",", ".")
        try:
            return float(raw)
        except ValueError:
            return 0.0
    return 0.0


def _extrair_texto(texto: str, regex: str) -> str:
    m = re.search(regex, texto, re.IGNORECASE)
    return m.group(1).strip() if m else ""


# =============================================================================
# CAMADA 1 — EXTRATOR ESTRUTURADO (pdfplumber)
# =============================================================================

def _camada1_extrator_texto(
    pagina, num_pagina: int, pdf_path: Path, perfil: PerfilFornecedor, fornecedor: str
) -> List[ProdutoPDF]:
    """Extrai produtos de página com texto selecionável via regex + tabelas."""
    produtos: List[ProdutoPDF] = []

    # Tenta tabelas primeiro
    try:
        tabelas = pagina.extract_tables() or []
        for tabela in tabelas:
            if not tabela or len(tabela) < 2:
                continue
            cabecalho = [str(c or "").lower() for c in tabela[0]]
            for idx, linha in enumerate(tabela[1:]):
                if not any(linha):
                    continue
                row = dict(zip(cabecalho, [str(c or "") for c in linha]))
                titulo = (
                    row.get("produto") or row.get("descrição") or
                    row.get("descricao") or row.get("item") or row.get("nome") or ""
                )
                codigo = (
                    row.get("código") or row.get("codigo") or
                    row.get("ref") or row.get("sku") or
                    _extrair_texto(titulo, perfil.regex_codigo)
                )
                ean_raw = row.get("ean") or row.get("ean13") or row.get("gtin") or ""
                preco_raw = (
                    row.get("preço") or row.get("preco") or
                    row.get("valor") or row.get("unit") or ""
                )
                if not titulo and not codigo:
                    continue
                p = ProdutoPDF(
                    fornecedor=fornecedor,
                    codigo_produto=codigo or _extrair_texto(titulo, perfil.regex_codigo),
                    titulo=titulo,
                    ean13=_extrair_texto(ean_raw, perfil.regex_ean) if ean_raw else "",
                    valor_unitario=_extrair_valor(preco_raw, perfil.regex_preco) if preco_raw else 0.0,
                    pagina_origem=num_pagina,
                    metodo_extracao="texto",
                    confianca=0.85,
                    hash_pagina=_hash_pagina(pdf_path, num_pagina, idx),
                )
                produtos.append(p)
    except Exception as e:
        log.warning(f"[Camada1] Erro em tabelas p.{num_pagina}: {e}")

    # Fallback: texto corrido com regex
    if not produtos:
        try:
            texto = pagina.extract_text() or ""
            blocos = re.split(r"\n{2,}", texto)
            for idx, bloco in enumerate(blocos):
                bloco = bloco.strip()
                if len(bloco) < 10:
                    continue
                codigo = _extrair_texto(bloco, perfil.regex_codigo)
                ean = _extrair_texto(bloco, perfil.regex_ean)
                preco = _extrair_valor(bloco, perfil.regex_preco)
                if not codigo and not ean and preco == 0.0:
                    continue
                titulo = bloco.split("\n")[0][:200]
                p = ProdutoPDF(
                    fornecedor=fornecedor,
                    codigo_produto=codigo,
                    titulo=titulo,
                    ean13=ean,
                    valor_unitario=preco,
                    pagina_origem=num_pagina,
                    metodo_extracao="texto",
                    confianca=0.70,
                    hash_pagina=_hash_pagina(pdf_path, num_pagina, idx),
                )
                produtos.append(p)
        except Exception as e:
            log.warning(f"[Camada1] Erro em texto corrido p.{num_pagina}: {e}")

    return produtos


# =============================================================================
# CAMADA 2 — VISION API (Gemini 1.5 Flash)
# =============================================================================

_GEMINI_PROMPT = """Você é um extrator de dados de catálogos de produtos.
Analise esta página do catálogo e retorne um array JSON com todos os produtos encontrados.
Para cada produto, extraia:
- titulo: nome/descrição do produto
- codigo_fabricante: código do produto (SKU, referência, MPN)
- ean: código EAN/GTIN de 13 dígitos (ou "" se não visível)
- preco_unitario: preço unitário em reais (número, 0 se não visível)
- preco_caixa: preço por caixa/embalagem (número, 0 se não visível)
- qtd_minima: quantidade mínima de compra (inteiro, 1 se não especificado)
- confianca: sua confiança na extração (0.0 a 1.0)

Se a página for capa, índice ou não contiver produtos, retorne [].
Retorne APENAS o JSON, sem texto adicional."""


def _pagina_para_imagem(doc, num_pagina: int, dpi: int) -> Optional[bytes]:
    """Converte página PDF para PNG usando pymupdf."""
    try:
        page = doc[num_pagina]
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        return pix.tobytes("png")
    except Exception as e:
        log.warning(f"[Camada2] Erro ao renderizar p.{num_pagina}: {e}")
        return None


def _camada2_vision_api(
    img_bytes: bytes, num_pagina: int, pdf_path: Path,
    fornecedor: str, api_key: str
) -> List[ProdutoPDF]:
    """Envia página como imagem para Gemini Flash e parseia JSON de volta."""
    if not _GENAI_OK:
        log.warning("[Camada2] google-generativeai não instalado")
        return []

    try:
        import PIL.Image
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(regras_pdf.GEMINI_MODEL)
        img = PIL.Image.open(io.BytesIO(img_bytes))

        response = model.generate_content(
            [img, _GEMINI_PROMPT],
            generation_config=genai.GenerationConfig(
                temperature=regras_pdf.GEMINI_TEMPERATURA,
                max_output_tokens=regras_pdf.GEMINI_MAX_OUTPUT_TOKENS,
                response_mime_type="application/json",
            ),
        )
        raw = response.text.strip()
        dados = json.loads(raw) if raw else []
        if not isinstance(dados, list):
            dados = []

        produtos: List[ProdutoPDF] = []
        for idx, item in enumerate(dados):
            confianca = float(item.get("confianca", 0.8))
            p = ProdutoPDF(
                fornecedor=fornecedor,
                codigo_produto=str(item.get("codigo_fabricante") or "").strip(),
                titulo=str(item.get("titulo") or "").strip(),
                ean13=str(item.get("ean") or "").strip(),
                valor_unitario=float(item.get("preco_unitario") or 0),
                valor_caixa=float(item.get("preco_caixa") or 0),
                qtd_minima=int(item.get("qtd_minima") or 1),
                pagina_origem=num_pagina,
                metodo_extracao="vision_api",
                confianca=confianca,
                revisar_manual=confianca < regras_pdf.CONFIANCA_MINIMA_API,
                hash_pagina=_hash_pagina(pdf_path, num_pagina, idx),
            )
            if p.titulo or p.codigo_produto:
                produtos.append(p)

        log.info(f"[Camada2] p.{num_pagina} → {len(produtos)} produto(s)")
        return produtos

    except Exception as e:
        log.warning(f"[Camada2] Falha p.{num_pagina}: {e}")
        return []


# =============================================================================
# CAMADA 3 — OCR LOCAL (EasyOCR) + Regex
# =============================================================================

_ocr_reader = None


def _obter_ocr_reader():
    global _ocr_reader
    if _ocr_reader is None:
        if not _EASYOCR_OK:
            raise ImportError("easyocr não instalado. Execute: pip install easyocr")
        _ocr_reader = easyocr.Reader(
            list(regras_pdf.OCR_IDIOMAS), gpu=regras_pdf.OCR_GPU
        )
    return _ocr_reader


def _camada3_ocr_local(
    img_bytes: bytes, num_pagina: int, pdf_path: Path,
    perfil: PerfilFornecedor, fornecedor: str
) -> List[ProdutoPDF]:
    """Extrai texto via EasyOCR e aplica regex para estruturar dados."""
    try:
        reader = _obter_ocr_reader()
        resultados = reader.readtext(img_bytes)
        linhas = [
            txt for (_, txt, conf) in resultados
            if conf >= regras_pdf.OCR_CONFIANCA_MINIMA
        ]
        texto = "\n".join(linhas)

        blocos = re.split(r"\n{2,}", texto) or [texto]
        produtos: List[ProdutoPDF] = []

        for idx, bloco in enumerate(blocos):
            bloco = bloco.strip()
            if len(bloco) < 8:
                continue
            codigo = _extrair_texto(bloco, perfil.regex_codigo)
            ean = _extrair_texto(bloco, perfil.regex_ean)
            preco = _extrair_valor(bloco, perfil.regex_preco)
            if not codigo and not ean and preco == 0.0:
                continue
            p = ProdutoPDF(
                fornecedor=fornecedor,
                codigo_produto=codigo,
                titulo=bloco.split("\n")[0][:200],
                ean13=ean,
                valor_unitario=preco,
                pagina_origem=num_pagina,
                metodo_extracao="ocr",
                confianca=0.50,
                revisar_manual=True,
                hash_pagina=_hash_pagina(pdf_path, num_pagina, idx),
            )
            produtos.append(p)

        log.info(f"[Camada3] p.{num_pagina} → {len(produtos)} produto(s) (OCR)")
        return produtos

    except Exception as e:
        log.warning(f"[Camada3] Falha p.{num_pagina}: {e}")
        return []


# =============================================================================
# COLETOR PRINCIPAL
# =============================================================================

class CatalogoPDFColetor:
    """Pipeline de rota inteligente para extração de catálogos PDF."""

    def __init__(
        self,
        fornecedor: str,
        perfil: str = "generico",
        api_key: str = None,
        cache: PDFCacheStore = None,
        pular_paginas_em_cache: bool = True,
    ) -> None:
        self.fornecedor = fornecedor
        self.perfil = PERFIS.get(perfil, PERFIS["generico"])
        self.api_key = api_key or os.environ.get("GOOGLE_API_KEY", "")
        self.cache = cache or PDFCacheStore()
        self.pular_em_cache = pular_paginas_em_cache

    def processar_pdf(self, pdf_path: Path) -> List[ProdutoPDF]:
        """Processa PDF completo e retorna todos os produtos extraídos."""
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF não encontrado: {pdf_path}")

        if not _FITZ_OK:
            raise ImportError("pymupdf não instalado. Execute: pip install pymupdf")

        doc = fitz.open(str(pdf_path))
        total_paginas = len(doc)
        todos_produtos: List[ProdutoPDF] = []

        log.info(f"[PDF] Iniciando '{pdf_path.name}' — {total_paginas} páginas")

        for num in range(total_paginas):
            produtos_pagina = self._processar_pagina(doc, num, pdf_path)
            todos_produtos.extend(produtos_pagina)

            for p in produtos_pagina:
                self.cache.upsert(p)

            if num % 10 == 0 and num > 0:
                self.cache.commit()
                log.info(f"[PDF] {num}/{total_paginas} páginas — {len(todos_produtos)} produtos")

        self.cache.commit()
        doc.close()
        log.info(
            f"[PDF] Concluído: {total_paginas} páginas → {len(todos_produtos)} produtos"
        )
        return todos_produtos

    def _processar_pagina(
        self, doc, num_pagina: int, pdf_path: Path
    ) -> List[ProdutoPDF]:
        """Roteia página para a camada correta."""
        # Pula se já em cache e pular_em_cache=True
        if self.pular_em_cache:
            hash_ref = _hash_pagina(pdf_path, num_pagina, 0)
            if self.cache.exists(hash_ref):
                return []

        # Render da página (pymupdf) — necessário para C2 e C3
        img_bytes = _pagina_para_imagem(doc, num_pagina, regras_pdf.PAGINA_DPI)

        # Tenta detectar cobertura de texto (Camada 1)
        cobertura = 0.0
        if _PDFPLUMBER_OK and img_bytes:
            try:
                import pdfplumber
                with pdfplumber.open(str(doc.name)) as pdf_pl:
                    if num_pagina < len(pdf_pl.pages):
                        cobertura = _calcular_cobertura_texto(pdf_pl.pages[num_pagina])
            except Exception:
                cobertura = 0.0

        log.debug(f"[PDF] p.{num_pagina + 1} cobertura={cobertura:.1%}")

        # Camada 1: texto suficiente
        if cobertura >= regras_pdf.COBERTURA_TEXTO_MINIMA and _PDFPLUMBER_OK:
            try:
                import pdfplumber
                with pdfplumber.open(str(doc.name)) as pdf_pl:
                    page = pdf_pl.pages[num_pagina]
                    produtos = _camada1_extrator_texto(
                        page, num_pagina + 1, pdf_path, self.perfil, self.fornecedor
                    )
                    if produtos:
                        return produtos
            except Exception as e:
                log.warning(f"[Camada1] Erro p.{num_pagina}: {e}")

        # Camada 2: Vision API
        if img_bytes and self.api_key:
            time.sleep(regras_pdf.DELAY_ENTRE_PAGINAS)
            produtos = _camada2_vision_api(
                img_bytes, num_pagina + 1, pdf_path, self.fornecedor, self.api_key
            )
            baixa_confianca = all(
                p.confianca < regras_pdf.CONFIANCA_MINIMA_API for p in produtos
            ) if produtos else True

            if produtos and not baixa_confianca:
                return produtos

        # Camada 3: OCR local
        if img_bytes:
            return _camada3_ocr_local(
                img_bytes, num_pagina + 1, pdf_path, self.perfil, self.fornecedor
            )

        return []

    def exportar_csv(self, caminho: Path = None, fornecedor: str = None) -> Path:
        fornecedor = fornecedor or self.fornecedor
        if caminho is None:
            data = datetime.now().strftime("%Y-%m-%d")
            caminho = ROOT_DIR / "relatorios" / f"{fornecedor.lower()}_{data}.csv"
        caminho.parent.mkdir(parents=True, exist_ok=True)
        n = self.cache.exportar_csv(caminho, fornecedor)
        log.info(f"[PDF] CSV exportado: {caminho} ({n} produtos)")
        return caminho


# =============================================================================
# CLI
# =============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Extrator de catálogos PDF")
    parser.add_argument("pdf", help="Caminho para o arquivo PDF")
    parser.add_argument("--fornecedor", default="", help="Nome do fornecedor")
    parser.add_argument(
        "--perfil", default="generico", choices=list(PERFIS.keys()),
        help="Perfil de extração"
    )
    parser.add_argument("--api-key", default="", help="Google API Key (ou via GOOGLE_API_KEY)")
    parser.add_argument("--sem-cache", action="store_true", help="Reprocessa todas as páginas")
    args = parser.parse_args()

    fornecedor = args.fornecedor or Path(args.pdf).stem
    coletor = CatalogoPDFColetor(
        fornecedor=fornecedor,
        perfil=args.perfil,
        api_key=args.api_key or None,
        pular_paginas_em_cache=not args.sem_cache,
    )
    produtos = coletor.processar_pdf(Path(args.pdf))
    csv_path = coletor.exportar_csv()
    print(f"\n✓ {len(produtos)} produtos extraídos → {csv_path}")
