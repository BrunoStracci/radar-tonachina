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
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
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

_gemini_model = None
_gemini_lock = threading.Lock()


def _obter_modelo_gemini(api_key: str):
    """Inicializa e cacheia o modelo Gemini (thread-safe)."""
    global _gemini_model
    if _gemini_model is None:
        with _gemini_lock:
            if _gemini_model is None:
                genai.configure(api_key=api_key)
                _gemini_model = genai.GenerativeModel(regras_pdf.GEMINI_MODEL)
    return _gemini_model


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
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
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

    def limpar_fornecedor(self, fornecedor: str) -> None:
        self.conn.execute("DELETE FROM produtos WHERE fornecedor = ?", (fornecedor,))
        self.conn.commit()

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
            writer = csv.DictWriter(
                f, 
                fieldnames=list(produtos[0].to_dict().keys()),
                delimiter=";"
            )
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

# CAMADA 2 — VISION API (Gemini 1.5 Flash)
# =============================================================================

_GEMINI_PROMPT = """Atue como um extrator de dados de e-commerce especializado. Analise esta imagem de catalogo de produtos.

Tarefa: Extraia TODOS os produtos visiveis na imagem, independentemente do layout, formato ou posicao.

Para cada produto encontrado, retorne um objeto JSON com:
- titulo: nome completo do produto (obrigatorio)
- codigo_fabricante: codigo/sku do produto (ex: ST-123, BMX-456)
- ean: codigo EAN/GTIN de 13 digitos (ou vazio se nao visivel)
- preco_unitario: preco unitario em reais (apenas numeros, 0 se nao visivel)
- preco_caixa: preco por caixa/embalagem (apenas numeros, 0 se nao visivel)
- qtd_minima: quantidade minima de compra (inteiro, 1 se nao especificado)
- confianca: sua confianca na extracao (0.0 a 1.0)

Regras obrigatorias:
1. Retorne APENAS um array JSON valido, SEM NENHUM TEXTO antes ou depois
2. Formato: [{"titulo": "...", "codigo_fabricante": "...", ...}]
3. Se nao houver produtos, retorne: []
4. Extraia TODOS os produtos visiveis, nao importa o layout
5. NAO inclua explicacoes, markdown, ou texto educado - apenas o JSON puro

Exemplo valido:
[{"titulo": "Produto A", "codigo_fabricante": "ST-123", "ean": "", "preco_unitario": 10.5, "preco_caixa": 0, "qtd_minima": 1, "confianca": 0.9}]"""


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


def _extrair_urls_imagem_produtos(
    img_bytes: bytes,
    page_dict: Dict,
    pdf_path: Path,
    num_pagina: int,
    dpi: int,
) -> List[str]:
    """Recorta as imagens dos produtos na página e gera URLs locais por produto.

    Quando a página não tiver blocos de imagem confiáveis, gera uma URL da página inteira
    como fallback para não deixar o campo vazio.
    """
    try:
        from PIL import Image

        base_dir = ROOT_DIR / "dados" / "imagens_pdf" / pdf_path.stem
        base_dir.mkdir(parents=True, exist_ok=True)

        imagem = Image.open(io.BytesIO(img_bytes))
        largura_img, altura_img = imagem.size
        if largura_img <= 0 or altura_img <= 0:
            return []

        escala = dpi / 72.0
        blocos = []
        for bloco in page_dict.get("blocks", []):
            if bloco.get("type") != 1:
                continue
            bbox = bloco.get("bbox") or []
            if len(bbox) != 4:
                continue
            x0, y0, x1, y1 = bbox
            largura = float(x1) - float(x0)
            altura = float(y1) - float(y0)
            if largura < 45 or altura < 45:
                continue
            if (largura * altura) < 6000:
                continue
            blocos.append((float(y0), float(x0), (float(x0), float(y0), float(x1), float(y1))))

        urls: List[str] = []

        if not blocos:
            arquivo = base_dir / f"p{num_pagina:03d}_page.png"
            if not arquivo.exists():
                imagem.save(arquivo)
            return [arquivo.as_uri()]

        blocos.sort(key=lambda item: (item[0], item[1]))
        for idx, (_, _, bbox) in enumerate(blocos, start=1):
            x0, y0, x1, y1 = bbox
            left = max(0, int(x0 * escala) - 3)
            top = max(0, int(y0 * escala) - 3)
            right = min(largura_img, int(x1 * escala) + 3)
            bottom = min(altura_img, int(y1 * escala) + 3)
            if right <= left or bottom <= top:
                continue

            crop = imagem.crop((left, top, right, bottom))
            if crop.width < 30 or crop.height < 30:
                continue

            arquivo = base_dir / f"p{num_pagina:03d}_img{idx:02d}.png"
            crop.save(arquivo)
            urls.append(arquivo.as_uri())

        if not urls:
            arquivo = base_dir / f"p{num_pagina:03d}_page.png"
            if not arquivo.exists():
                imagem.save(arquivo)
            return [arquivo.as_uri()]

        return urls

    except Exception as e:
        log.warning(f"[Camada2] Erro ao extrair imagens p.{num_pagina}: {e}")
        return []


def _camada2_vision_api(
    img_bytes: bytes, num_pagina: int, pdf_path: Path,
    fornecedor: str, api_key: str, urls_imagem: Optional[List[str]] = None
) -> List[ProdutoPDF]:
    """Envia página como imagem para Gemini Flash e parseia JSON de volta."""
    if not _GENAI_OK:
        log.warning("[Camada2] google-generativeai não instalado")
        return []

    try:
        import PIL.Image
        model = _obter_modelo_gemini(api_key)
        img = PIL.Image.open(io.BytesIO(img_bytes))

        response = model.generate_content(
            [img, _GEMINI_PROMPT],
            generation_config=genai.GenerationConfig(
                temperature=regras_pdf.GEMINI_TEMPERATURA,
                max_output_tokens=regras_pdf.GEMINI_MAX_OUTPUT_TOKENS,
            ),
        )
        raw = response.text.strip()
        
        # === LIMPEZA ROBUSTA DO JSON ===
        # Remove blocos markdown de código
        if raw.startswith("```json"):
            raw = raw[7:]
        elif raw.startswith("```"):
            raw = raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()
        
        # Remove texto antes do primeiro '['
        idx_start = raw.find('[')
        if idx_start != -1:
            raw = raw[idx_start:]
        
        # Remove texto depois do último ']'
        idx_end = raw.rfind(']')
        if idx_end != -1:
            raw = raw[:idx_end + 1]
        
        raw = raw.strip()
        
        dados = []
        try:
            dados = json.loads(raw) if raw else []
        except json.JSONDecodeError as e:
            # Última tentativa: extrair array com regex
            match = re.search(r'\[.*\]', raw, re.DOTALL)
            if match:
                try:
                    dados = json.loads(match.group(0))
                except json.JSONDecodeError:
                    pass
            
            if not dados:
                log.error(f"[Camada2] JSON invalido p.{num_pagina}")
                log.error(f"[Camada2] Resposta bruta: {response.text[:500]}")
        
        if not isinstance(dados, list):
            log.warning(f"[Camada2] Resposta nao eh lista p.{num_pagina}: {type(dados)}")
            dados = []

        produtos: List[ProdutoPDF] = []
        for idx, item in enumerate(dados):
            confianca = float(item.get("confianca", 0.8))
            url_imagem = ""
            if urls_imagem:
                if idx < len(urls_imagem):
                    url_imagem = urls_imagem[idx]
                else:
                    url_imagem = urls_imagem[-1]
            p = ProdutoPDF(
                fornecedor=fornecedor,
                codigo_produto=str(item.get("codigo_fabricante") or "").strip(),
                titulo=str(item.get("titulo") or "").strip(),
                ean13=str(item.get("ean") or "").strip(),
                valor_unitario=float(item.get("preco_unitario") or 0),
                valor_caixa=float(item.get("preco_caixa") or 0),
                qtd_minima=int(item.get("qtd_minima") or 1),
                url_imagem=url_imagem,
                pagina_origem=num_pagina,
                metodo_extracao="vision_api",
                confianca=confianca,
                revisar_manual=confianca < regras_pdf.CONFIANCA_MINIMA_API,
                hash_pagina=_hash_pagina(pdf_path, num_pagina, idx),
            )
            if p.titulo or p.codigo_produto:
                produtos.append(p)

        log.info(f"[Camada2] p.{num_pagina} -> {len(produtos)} produto(s)")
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
            raise ImportError("easyocr nao instalado. Execute: pip install easyocr")
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _ocr_reader = easyocr.Reader(
                list(regras_pdf.OCR_IDIOMAS), 
                gpu=regras_pdf.OCR_GPU,
                verbose=False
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

        log.info(f"[Camada3] p.{num_pagina} -> {len(produtos)} produto(s) (OCR)")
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
        self._pdf_path: Optional[Path] = None

    def processar_pdf(self, pdf_path: Path) -> List[ProdutoPDF]:
        """Processa PDF completo usando workers paralelos."""
        pdf_path = Path(pdf_path)
        self._pdf_path = pdf_path
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF não encontrado: {pdf_path}")
        if not _FITZ_OK:
            raise ImportError("pymupdf não instalado. Execute: pip install pymupdf")

        if not self.pular_em_cache:
            self.cache.limpar_fornecedor(self.fornecedor)

        # Inicializa modelo Gemini uma vez antes de paralelizar
        if self.api_key:
            _obter_modelo_gemini(self.api_key)

        doc = fitz.open(str(pdf_path))
        total_paginas = len(doc)
        doc.close()

        log.info(f"[PDF] Iniciando '{pdf_path.name}' - {total_paginas} paginas")

        # Determina páginas a processar (pula cache)
        paginas_a_processar = []
        for num in range(total_paginas):
            if self.pular_em_cache:
                hash_ref = _hash_pagina(pdf_path, num, 0)
                if self.cache.exists(hash_ref):
                    continue
            paginas_a_processar.append(num)

        em_cache = total_paginas - len(paginas_a_processar)
        log.info(
            f"[PDF] {len(paginas_a_processar)} páginas para processar"
            f" ({em_cache} em cache) - {regras_pdf.WORKERS_PARALELOS} workers"
        )

        todos_produtos: List[ProdutoPDF] = []
        cache_lock = threading.Lock()
        concluidas = 0

        def _processar_num(num: int) -> List[ProdutoPDF]:
            try:
                thread_doc = fitz.open(str(pdf_path))
                page = thread_doc[num]
                page_dict = page.get_text("dict")
                img = _pagina_para_imagem(thread_doc, num, regras_pdf.PAGINA_DPI)
                urls_imagem = _extrair_urls_imagem_produtos(
                    img, page_dict, pdf_path, num + 1, regras_pdf.PAGINA_DPI
                ) if img else []
                thread_doc.close()
            except Exception as e:
                log.warning(f"[PDF] Render erro p.{num + 1}: {e}")
                return []
            return self._processar_pagina_img(img, num, pdf_path, urls_imagem)

        workers = min(regras_pdf.WORKERS_PARALELOS, max(1, len(paginas_a_processar)))
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(_processar_num, num): num for num in paginas_a_processar}
            for future in as_completed(futures):
                num = futures[future]
                try:
                    produtos = future.result()
                except Exception as e:
                    log.warning(f"[PDF] Thread erro p.{num + 1}: {e}")
                    produtos = []

                with cache_lock:
                    todos_produtos.extend(produtos)
                    for p in produtos:
                        self.cache.upsert(p)
                    concluidas += 1
                    if concluidas % 10 == 0:
                        self.cache.commit()
                        log.info(
                            f"[PDF] {concluidas}/{len(paginas_a_processar)} págs"
                            f" - {len(todos_produtos)} produtos"
                        )

        self.cache.commit()
        log.info(f"[PDF] Concluido: {len(paginas_a_processar)} paginas -> {len(todos_produtos)} produtos")
        return todos_produtos

    def _processar_pagina_img(
        self, img_bytes: Optional[bytes], num_pagina: int, pdf_path: Path, urls_imagem: Optional[List[str]] = None
    ) -> List[ProdutoPDF]:
        """Processa página já renderizada como imagem via Vision API."""
        if not img_bytes or not self.api_key:
            return []
        return _camada2_vision_api(
            img_bytes, num_pagina + 1, pdf_path, self.fornecedor, self.api_key, urls_imagem
        )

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
    print(f"\n[OK] {len(produtos)} produtos extraidos -> {csv_path}")
