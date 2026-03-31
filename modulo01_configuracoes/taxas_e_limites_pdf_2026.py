from dataclasses import dataclass


# =============================================================================
# CONFIGURAÇÕES DO PIPELINE PDF — 2026
# =============================================================================

@dataclass(frozen=True)
class RegrasPDF2026:

    # =========================================================================
    # ROTEAMENTO DE CAMADAS
    # =========================================================================
    COBERTURA_TEXTO_MINIMA: float = 0.70     # >= 70% chars → Camada 1 (texto)
    CONFIANCA_MINIMA_API: float = 0.50       # < 0.5 → cai para Camada 3 (OCR)

    # =========================================================================
    # CAMADA 1 — EXTRATOR ESTRUTURADO (pdfplumber)
    # =========================================================================
    TABELA_SNAP_TOLERANCE: int = 3           # px snap para detecção de tabelas
    TABELA_JOIN_TOLERANCE: int = 3

    # =========================================================================
    # CAMADA 2 — VISION API (Gemini 1.5 Flash)
    # =========================================================================
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_MAX_OUTPUT_TOKENS: int = 8192
    GEMINI_TEMPERATURA: float = 0.1          # Baixo = mais determinístico
    PAGINA_DPI: int = 100                    # Resolução render PNG (100 = rápido, bom custo-benefício)
    PAGINAS_POR_LOTE: int = 1                # Páginas enviadas por chamada API
    DELAY_ENTRE_PAGINAS: float = 0.0         # sem delay (billing ativo)
    WORKERS_PARALELOS: int = 4               # threads paralelas para Vision API

    # =========================================================================
    # CAMADA 3 — OCR LOCAL (EasyOCR)
    # =========================================================================
    OCR_IDIOMAS: tuple = ("pt", "en")        # Idiomas OCR
    OCR_GPU: bool = False                    # False = CPU (sem GPU necessária)
    OCR_CONFIANCA_MINIMA: float = 0.40       # Abaixo disso = revisar_manual

    # =========================================================================
    # CACHE
    # =========================================================================
    CACHE_TTL_HORAS: int = 720               # 30 dias (catálogos mudam pouco)


# Instância pronta para uso
regras_pdf = RegrasPDF2026()
