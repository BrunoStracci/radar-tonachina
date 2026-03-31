"""Coletor Clink v2 - Exportação para Planilhas Estruturadas.

Coleta dados do site Clink Import e exporta para planilhas CSV:
- fornecedor_clink.csv (dados do fornecedor)
- todos_produtos.csv (consolidado)

Com cache SQLite para retomada após falhas.
"""

import asyncio
import csv
from datetime import datetime
import re
import sqlite3
import sys
import time
import unicodedata
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Optional, Dict, Iterable
from urllib.parse import urljoin

from playwright.async_api import async_playwright, Page

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from modulo01_configuracoes import Senhas, log


# Dicionario central de seletores CSS - strings combinadas para performance
SELETORES = {
    "login": {
        "campo_usuario": 'input[name="username"], input[name="email"], input[type="email"], input[id="username"], input[placeholder*="email" i]',
        "campo_senha": 'input[name="password"], input[type="password"], input[id="password"], input[placeholder*="senha" i]',
        "botao_entrar": 'button[type="submit"], input[type="submit"], button:has-text("Entrar"), button:has-text("Acessar"), button:has-text("Login"), .f1-modal-login__button',
        "texto_acionar_login": 'span:has-text("Faça seu login"), span:has-text("Faca seu login"), text="Faça seu login", text="Faca seu login", [class*="login"]:has-text("login")',
    },
    "categorias": {
        "links_produtos": 'a[href*="/produto/"]',
    },
}


@dataclass
class ProdutoClink:
    """Estrutura completa para planilha de importacao."""
    # Identificacao
    fornecedor: str = "Clink"
    codigo_produto: str = ""  # SKU fornecedor (ex: CK4527)
    titulo: str = ""
    ean13: str = ""
    
    # Precos e Quantidades
    valor_unitario: float = 0.0
    valor_caixa: float = 0.0
    qtd_caixa_master: int = 0
    qtd_minima: int = 0
    
    # Produto - Medidas (em cm)
    peso_liquido_produto: float = 0.0
    peso_bruto_produto: float = 0.0
    altura_produto: float = 0.0
    largura_produto: float = 0.0
    comprimento_produto: float = 0.0
    
    # Caixa - Medidas (em cm)
    peso_liquido_caixa: float = 0.0
    peso_bruto_caixa: float = 0.0
    altura_caixa: float = 0.0
    largura_caixa: float = 0.0
    comprimento_caixa: float = 0.0
    cubagem_caixa: float = 0.0
    
    # Atributos
    cor: str = ""
    tipo_embalagem: str = ""
    material: str = ""
    tributa_ipi: str = ""
    
    # Referencias
    codigo_barras_caixa: str = ""
    categoria: str = ""
    url_produto: str = ""  # Chave primaria para cache
    url_imagem: str = ""
    
    # Descricao completa (para referencia)
    descricao_completa: str = ""
    
    def to_dict(self) -> Dict[str, str]:
        """Converte produto para dicionario (compatibilidade SQLite)."""
        return {
            "url_produto": self.url_produto,
            "fornecedor": self.fornecedor,
            "codigo_produto": self.codigo_produto,
            "titulo": self.titulo,
            "ean13": self.ean13,
            "valor_unitario": str(self.valor_unitario),
            "valor_caixa": str(self.valor_caixa),
            "qtd_caixa_master": str(self.qtd_caixa_master),
            "qtd_minima": str(self.qtd_minima),
            "peso_liquido_produto": str(self.peso_liquido_produto),
            "peso_bruto_produto": str(self.peso_bruto_produto),
            "altura_produto": str(self.altura_produto),
            "largura_produto": str(self.largura_produto),
            "comprimento_produto": str(self.comprimento_produto),
            "peso_liquido_caixa": str(self.peso_liquido_caixa),
            "peso_bruto_caixa": str(self.peso_bruto_caixa),
            "altura_caixa": str(self.altura_caixa),
            "largura_caixa": str(self.largura_caixa),
            "comprimento_caixa": str(self.comprimento_caixa),
            "cubagem_caixa": str(self.cubagem_caixa),
            "cor": self.cor,
            "tipo_embalagem": self.tipo_embalagem,
            "material": self.material,
            "tributa_ipi": self.tributa_ipi,
            "codigo_barras_caixa": self.codigo_barras_caixa,
            "categoria": self.categoria,
            "url_imagem": self.url_imagem,
            "descricao_completa": self.descricao_completa,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "ProdutoClink":
        """Cria produto a partir de dicionario (compatibilidade SQLite)."""
        return cls(
            url_produto=data.get("url_produto", ""),
            fornecedor=data.get("fornecedor", "Clink"),
            codigo_produto=data.get("codigo_produto", ""),
            titulo=data.get("titulo", ""),
            ean13=data.get("ean13", ""),
            valor_unitario=float(data.get("valor_unitario", "0") or "0"),
            valor_caixa=float(data.get("valor_caixa", "0") or "0"),
            qtd_caixa_master=int(float(data.get("qtd_caixa_master", "0") or "0")),
            qtd_minima=int(float(data.get("qtd_minima", "0") or "0")),
            peso_liquido_produto=float(data.get("peso_liquido_produto", "0") or "0"),
            peso_bruto_produto=float(data.get("peso_bruto_produto", "0") or "0"),
            altura_produto=float(data.get("altura_produto", "0") or "0"),
            largura_produto=float(data.get("largura_produto", "0") or "0"),
            comprimento_produto=float(data.get("comprimento_produto", "0") or "0"),
            peso_liquido_caixa=float(data.get("peso_liquido_caixa", "0") or "0"),
            peso_bruto_caixa=float(data.get("peso_bruto_caixa", "0") or "0"),
            altura_caixa=float(data.get("altura_caixa", "0") or "0"),
            largura_caixa=float(data.get("largura_caixa", "0") or "0"),
            comprimento_caixa=float(data.get("comprimento_caixa", "0") or "0"),
            cubagem_caixa=float(data.get("cubagem_caixa", "0") or "0"),
            cor=data.get("cor", ""),
            tipo_embalagem=data.get("tipo_embalagem", ""),
            material=data.get("material", ""),
            tributa_ipi=data.get("tributa_ipi", ""),
            codigo_barras_caixa=data.get("codigo_barras_caixa", ""),
            categoria=data.get("categoria", ""),
            url_imagem=data.get("url_imagem", ""),
            descricao_completa=data.get("descricao_completa", ""),
        )

    def _valor_float(self, valor) -> float:
        try:
            return round(float(valor or 0), 4)
        except (TypeError, ValueError):
            return 0.0

    def tem_mudancas_relevantes(self, outro: "ProdutoClink") -> bool:
        """Compara apenas preço e medidas, que são os campos que exigem atualização."""
        campos_relevantes = (
            "valor_unitario",
            "valor_caixa",
            "peso_liquido_produto",
            "peso_bruto_produto",
            "altura_produto",
            "largura_produto",
            "comprimento_produto",
            "peso_liquido_caixa",
            "peso_bruto_caixa",
            "altura_caixa",
            "largura_caixa",
            "comprimento_caixa",
            "cubagem_caixa",
        )

        for campo in campos_relevantes:
            atual = self._valor_float(getattr(self, campo, 0))
            antigo = self._valor_float(getattr(outro, campo, 0))
            if atual != antigo:
                return True

        return False

    def mesclar_com(self, base: "ProdutoClink") -> "ProdutoClink":
        """Mescla dados novos sobre uma base anterior, preservando valores antigos quando o novo vier vazio."""
        dados = asdict(base)
        atual = asdict(self)

        for chave, valor in atual.items():
            if chave == "url_produto":
                continue

            if isinstance(valor, str):
                if valor.strip():
                    dados[chave] = valor
            elif isinstance(valor, (int, float)):
                if float(valor) != 0.0:
                    dados[chave] = valor

        return ProdutoClink(**dados)


class SQLiteCacheStore:
    """Cache local SQLite para produtos Clink - permite retomada apos falhas e consulta offline."""
    
    def __init__(self, db_path: Path = None, ttl_horas: int = 24) -> None:
        if db_path is None:
            db_path = Path("cache_clink.db")
        self.db_path = db_path
        self.ttl_horas = ttl_horas
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_db()
    
    def _init_db(self) -> None:
        """Inicializa tabela com colunas dinamicas e campos de controle."""
        # Colunas do ProdutoClink
        campos = [
            "url_produto", "fornecedor", "codigo_produto", "titulo", "ean13",
            "valor_unitario", "valor_caixa", "qtd_caixa_master", "qtd_minima",
            "peso_liquido_produto", "peso_bruto_produto", "altura_produto",
            "largura_produto", "comprimento_produto", "peso_liquido_caixa",
            "peso_bruto_caixa", "altura_caixa", "largura_caixa", "comprimento_caixa",
            "cubagem_caixa", "cor", "tipo_embalagem", "material", "tributa_ipi",
            "codigo_barras_caixa", "categoria", "url_imagem", "descricao_completa",
            "data_coleta", "ativo"  # Campos de controle
        ]
        
        # Cria tabela
        field_sql = ", ".join([f'"{c}" TEXT' for c in campos if c != "url_produto"])
        self.conn.execute(
            f"CREATE TABLE IF NOT EXISTS produtos (url_produto TEXT PRIMARY KEY, {field_sql})"
        )
        
        # Adiciona colunas novas se existirem (migração automática)
        existing_cols = {
            row[1] for row in self.conn.execute("PRAGMA table_info(produtos)").fetchall()
        }
        for col in campos:
            if col in existing_cols:
                continue
            self.conn.execute(f'ALTER TABLE produtos ADD COLUMN "{col}" TEXT')
            print(f"[MIGRACAO] Coluna '{col}' adicionada ao cache")
        
        # Cria índice para data_coleta (performance)
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_data_coleta ON produtos(data_coleta)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_ativo ON produtos(ativo)")
        
        self.conn.commit()
    
    def close(self) -> None:
        """Fecha conexao com banco."""
        self.conn.close()
    
    def _data_atual(self) -> str:
        """Retorna data/hora atual no formato ISO."""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def is_stale(self, url_produto: str, max_age_horas: int = None) -> bool:
        """Verifica se produto está desatualizado (TTL expirado)."""
        if max_age_horas is None:
            max_age_horas = self.ttl_horas
        
        row = self.conn.execute(
            "SELECT data_coleta, ativo FROM produtos WHERE url_produto = ?",
            (url_produto,)
        ).fetchone()
        
        if row is None:
            return True  # Não existe = stale
        
        # Se inativo, considera stale
        if row["ativo"] == "0":
            return True
        
        # Verifica TTL
        from datetime import datetime, timedelta
        try:
            data_coleta = datetime.fromisoformat(row["data_coleta"] or "2000-01-01")
            limite = datetime.now() - timedelta(hours=max_age_horas)
            return data_coleta < limite
        except:
            return True  # Data inválida = stale
    
    def get(self, url_produto: str, verificar_ttl: bool = True) -> Optional[ProdutoClink]:
        """Recupera produto do cache pelo URL."""
        if verificar_ttl and self.is_stale(url_produto):
            return None  # TTL expirado
        
        row = self.conn.execute(
            "SELECT * FROM produtos WHERE url_produto = ? AND ativo != '0'",
            (url_produto,)
        ).fetchone()
        
        if row is None:
            return None
        
        data = {k: (row[k] or "") for k in row.keys()}
        return ProdutoClink.from_dict(data)
    
    def exists(self, url_produto: str, verificar_ttl: bool = True) -> bool:
        """Verifica se produto existe e está atualizado no cache."""
        if verificar_ttl:
            return not self.is_stale(url_produto)
        
        row = self.conn.execute(
            "SELECT 1 FROM produtos WHERE url_produto = ? AND ativo != '0'",
            (url_produto,)
        ).fetchone()
        return row is not None
    
    def upsert(self, produto: ProdutoClink) -> None:
        """Salva ou atualiza produto no cache com timestamp."""
        data = produto.to_dict()
        data["data_coleta"] = self._data_atual()
        data["ativo"] = "1"
        
        campos = list(data.keys())
        placeholders = ", ".join(["?" for _ in campos])
        quoted_cols = ", ".join([f'"{c}"' for c in campos])
        update_cols = ", ".join([f'"{c}" = excluded."{c}"' for c in campos if c != "url_produto"])
        
        self.conn.execute(
            f"INSERT INTO produtos ({quoted_cols}) VALUES ({placeholders}) "
            f"ON CONFLICT(url_produto) DO UPDATE SET {update_cols}",
            tuple(data[c] for c in campos),
        )
    
    def marcar_inativo(self, url_produto: str) -> None:
        """Marca produto como inativo (removido do site)."""
        self.conn.execute(
            "UPDATE produtos SET ativo = '0' WHERE url_produto = ?",
            (url_produto,)
        )
        self.conn.commit()
    
    def limpar_stale(self, max_age_horas: int = None) -> int:
        """Remove produtos antigos (retorna quantidade removida)."""
        if max_age_horas is None:
            max_age_horas = self.ttl_horas
        
        from datetime import datetime, timedelta
        limite = (datetime.now() - timedelta(hours=max_age_horas)).isoformat()
        
        cur = self.conn.execute(
            "DELETE FROM produtos WHERE data_coleta < ?",
            (limite,)
        )
        self.conn.commit()
        return cur.rowcount
    
    def commit(self) -> None:
        """Commit das alteracoes."""
        self.conn.commit()
    
    def iter_records(self, apenas_ativos: bool = True) -> Iterable[ProdutoClink]:
        """Itera sobre produtos do cache."""
        query = "SELECT * FROM produtos"
        if apenas_ativos:
            query += " WHERE ativo != '0'"
        
        cur = self.conn.execute(query)
        for row in cur.fetchall():
            data = {k: (row[k] or "") for k in row.keys()}
            yield ProdutoClink.from_dict(data)
    
    def count(self, apenas_ativos: bool = True) -> int:
        """Retorna quantidade de produtos no cache."""
        query = "SELECT COUNT(*) FROM produtos"
        if apenas_ativos:
            query += " WHERE ativo != '0'"
        
        row = self.conn.execute(query).fetchone()
        return row[0] if row else 0
    
    def get_urls_cacheadas(self, apenas_validas: bool = True) -> set:
        """Retorna URLs cacheadas (opcional: apenas não-stale)."""
        if apenas_validas:
            # Retorna apenas URLs que não estão stale
            from datetime import datetime, timedelta
            limite = (datetime.now() - timedelta(hours=self.ttl_horas)).isoformat()
            cur = self.conn.execute(
                "SELECT url_produto FROM produtos WHERE ativo != '0' AND data_coleta > ?",
                (limite,)
            )
        else:
            cur = self.conn.execute("SELECT url_produto FROM produtos WHERE ativo != '0'")
        
        return {row[0] for row in cur.fetchall()}
    
    def estatisticas(self) -> dict:
        """Retorna estatísticas do cache."""
        total = self.count(apenas_ativos=False)
        ativos = self.count(apenas_ativos=True)
        stale = self.conn.execute(
            "SELECT COUNT(*) FROM produtos WHERE ativo != '0' AND "
            "(data_coleta < datetime('now', '-{} hours') OR data_coleta IS NULL)".format(self.ttl_horas)
        ).fetchone()[0]
        
        return {
            "total": total,
            "ativos": ativos,
            "inativos": total - ativos,
            "stale": stale,
            "validos": ativos - stale,
            "ttl_horas": self.ttl_horas,
        }


class ColetorClink:
    """Coletor de produtos do site Clink Import com exportação para planilhas e cache SQLite."""

    URL_BASE = "https://clinkimport.com"
    URL_LOGIN = f"{URL_BASE}/cliente/entrar"
    URL_CATEGORIAS = f"{URL_BASE}/categorias"

    def __init__(self, usuario: str, senha: str, cache: SQLiteCacheStore = None, force_recollection: bool = False):
        self.usuario = usuario
        self.senha = senha
        self.produtos: List[ProdutoClink] = []
        self.cache = cache  # Cache SQLite opcional para retomada
        self.force_recollection = force_recollection  # Ignorar cache e recolher tudo

    def _produto_ja_coletado(self, url: str) -> bool:
        """Verifica se produto ja existe no cache (respeita force_recollection)."""
        if self.force_recollection:
            return False  # Força recolecao
        if self.cache is None:
            return False
        return self.cache.exists(url)
    
    def _salvar_produto_cache(self, produto: ProdutoClink) -> None:
        """Salva produto no cache SQLite."""
        if self.cache is not None and produto.url_produto:
            self.cache.upsert(produto)
            self.cache.commit()

    async def _obter_texto_primeiro(self, page: Page, seletor: str, timeout: int = 3000) -> str:
        """Lê o primeiro texto não vazio para um seletor CSS combinado."""
        try:
            locator = page.locator(seletor)
            if await locator.count() == 0:
                return ""

            try:
                await locator.first.wait_for(state="attached", timeout=timeout)
            except:
                pass

            textos = await locator.all_inner_texts()
            for texto in textos:
                texto = (texto or "").strip()
                if texto:
                    return texto

            textos = await locator.all_text_contents()
            for texto in textos:
                texto = (texto or "").strip()
                if texto:
                    return texto
        except:
            pass

        try:
            texto = await page.text_content(seletor)
            return (texto or "").strip()
        except:
            return ""

    async def _obter_atributo_primeiro(self, page: Page, seletor: str, atributo: str) -> str:
        """Lê o primeiro atributo não vazio para um seletor CSS combinado."""
        try:
            locator = page.locator(seletor)
            if await locator.count() == 0:
                return ""

            valores = await locator.evaluate_all(
                f"""(els) => els.map(el => el.getAttribute('{atributo}') || '').filter(Boolean)"""
            )
            for valor in valores:
                valor = (valor or "").strip()
                if valor:
                    return valor
        except:
            pass

        try:
            valor = await page.get_attribute(seletor, atributo)
            return (valor or "").strip()
        except:
            return ""

    def _extrair_texto_por_rotulo(self, texto: str, rotulos: List[str]) -> str:
        """Extrai o valor textual apos um rotulo conhecido."""
        if not texto:
            return ""

        texto_normalizado = re.sub(r"\s+", " ", texto)
        for rotulo in rotulos:
            padrao = rf"{rotulo}\s*[:\-]?\s*([^\|\n\r]+)"
            match = re.search(padrao, texto_normalizado, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return ""

    def _extrair_numero_por_rotulo(self, texto: str, rotulos: List[str]) -> float:
        """Extrai numero apos um rotulo conhecido."""
        if not texto:
            return 0.0

        texto_normalizado = re.sub(r"\s+", " ", texto)
        for rotulo in rotulos:
            padrao = rf"{rotulo}\s*[:\-]?\s*(?:R\$\s*)?([\d.,]+)"
            match = re.search(padrao, texto_normalizado, re.IGNORECASE)
            if match:
                valor = self._extrair_numero(match.group(1))
                if valor > 0:
                    return valor
        return 0.0

    def _extrair_ean13(self, texto: str) -> str:
        """Extrai um EAN13 de forma restritiva a partir do texto bruto."""
        if not texto:
            return ""

        padroes = [
            r"(?:EAN13|EAN 13|EAN)\s*[:\-]?\s*([0-9][0-9\s\-]{7,20})",
            r"(?:EAN13|EAN 13|EAN)\s*[:\-]?\s*([0-9]{8,14})",
        ]

        for padrao in padroes:
            match = re.search(padrao, texto, re.IGNORECASE)
            if match:
                digits = re.sub(r"\D", "", match.group(1))
                if 8 <= len(digits) <= 14:
                    return digits[:14]

        for linha in texto.splitlines():
            if re.search(r"EAN", linha, re.IGNORECASE):
                for padrao in padroes:
                    match = re.search(padrao, linha, re.IGNORECASE)
                    if match:
                        digits = re.sub(r"\D", "", match.group(1))
                        if 8 <= len(digits) <= 14:
                            return digits[:14]

        return ""

    def _extrair_valor_monetario_por_rotulo(self, texto: str, rotulos: List[str]) -> float:
        """Extrai o primeiro valor monetario apos um rotulo conhecido."""
        if not texto:
            return 0.0

        texto_normalizado = re.sub(r"\s+", " ", texto)
        for rotulo in rotulos:
            padrao = rf"{rotulo}.*?R\$\s*([\d.,]+)"
            match = re.search(padrao, texto_normalizado, re.IGNORECASE)
            if match:
                valor = self._extrair_numero(match.group(1))
                if valor > 0:
                    return valor
        return 0.0

    async def _expandir_especificacoes(self, page: Page) -> None:
        """Clica na aba/accordion de Especificações para exibir a ficha técnica."""
        seletores = [
            'span:has-text("Especificações")',
            'span:has-text("Especificacoes")',
            'button:has-text("Especificações")',
            'button:has-text("Especificacoes")',
            '[role="button"]:has-text("Especificações")',
            '[role="button"]:has-text("Especificacoes")',
        ]

        for seletor in seletores:
            try:
                locator = page.locator(seletor)
                if await locator.count() > 0:
                    await locator.first.click(timeout=4000, force=True)
                    await page.wait_for_timeout(700)
                    return
            except:
                continue

    async def _expandir_informacoes_produto(self, page: Page) -> None:
        """Clica na aba/accordion de Informações do produto para exibir a descrição completa."""
        seletores = [
            'span:has-text("Informações do produto")',
            'span:has-text("Informacoes do produto")',
            'button:has-text("Informações do produto")',
            'button:has-text("Informacoes do produto")',
            '[role="button"]:has-text("Informações do produto")',
            '[role="button"]:has-text("Informacoes do produto")',
        ]

        for seletor in seletores:
            try:
                locator = page.locator(seletor)
                if await locator.count() > 0:
                    await locator.first.click(timeout=4000, force=True)
                    await page.wait_for_timeout(700)
                    return
            except:
                continue

    async def _obter_texto_ultimo(self, page: Page, seletor: str, timeout: int = 3000) -> str:
        """Lê o último texto não vazio para um seletor CSS combinado."""
        try:
            locator = page.locator(seletor)
            if await locator.count() == 0:
                return ""

            try:
                await locator.first.wait_for(state="attached", timeout=timeout)
            except:
                pass

            textos = await locator.all_inner_texts()
            for texto in reversed(textos):
                texto = (texto or "").strip()
                if texto:
                    return texto

            textos = await locator.all_text_contents()
            for texto in reversed(textos):
                texto = (texto or "").strip()
                if texto:
                    return texto
        except:
            pass

        try:
            texto = await page.text_content(seletor)
            return (texto or "").strip()
        except:
            return ""

    def _extrair_bloco_entre_rotulos(self, texto: str, rotulo_inicio: str, rotulos_fim: Optional[List[str]] = None) -> str:
        """Extrai um bloco de texto entre um rotulo inicial e os proximos rotulos finais."""
        if not texto:
            return ""

        texto_normalizado = re.sub(r"\r", "\n", texto)
        match_inicio = re.search(re.escape(rotulo_inicio), texto_normalizado, re.IGNORECASE)
        if not match_inicio:
            return ""

        inicio = match_inicio.end()
        fim = len(texto_normalizado)

        if rotulos_fim:
            possiveis_fins = []
            trecho_restante = texto_normalizado[inicio:]
            for rotulo_fim in rotulos_fim:
                match_fim = re.search(re.escape(rotulo_fim), trecho_restante, re.IGNORECASE)
                if match_fim:
                    possiveis_fins.append(inicio + match_fim.start())
            if possiveis_fins:
                fim = min(possiveis_fins)

        bloco = texto_normalizado[inicio:fim].strip()
        bloco = re.sub(r"\n{3,}", "\n\n", bloco)
        return bloco.strip(" :-\n\t")

    def _trecho_contexto(self, texto: str, padroes: List[str], janela: int = 180) -> str:
        """Retorna um trecho curto do texto ao redor do primeiro padrao encontrado."""
        if not texto:
            return ""

        texto_normalizado = re.sub(r"\s+", " ", texto).strip()
        for padrao in padroes:
            match = re.search(padrao, texto_normalizado, re.IGNORECASE)
            if match:
                inicio = max(match.start() - janela, 0)
                fim = min(match.end() + janela, len(texto_normalizado))
                return texto_normalizado[inicio:fim]

        return ""

    def _diagnosticar_completude(self, produto: ProdutoClink) -> tuple:
        """Retorna campos principais preenchidos e faltantes para diagnostico."""
        campos = {
            "codigo_produto": produto.codigo_produto,
            "titulo": produto.titulo,
            "valor_unitario": produto.valor_unitario,
            "valor_caixa": produto.valor_caixa,
            "qtd_caixa_master": produto.qtd_caixa_master,
            "qtd_minima": produto.qtd_minima,
            "ean13": produto.ean13,
            "tipo_embalagem": produto.tipo_embalagem,
            "codigo_barras_caixa": produto.codigo_barras_caixa,
            "descricao_completa": produto.descricao_completa,
            "url_imagem": produto.url_imagem,
            "peso_liquido_produto": produto.peso_liquido_produto,
            "altura_produto": produto.altura_produto,
            "largura_produto": produto.largura_produto,
            "comprimento_produto": produto.comprimento_produto,
            "altura_caixa": produto.altura_caixa,
            "largura_caixa": produto.largura_caixa,
            "comprimento_caixa": produto.comprimento_caixa,
            "cubagem_caixa": produto.cubagem_caixa,
        }

        preenchidos = []
        faltantes = []
        for nome, valor in campos.items():
            if isinstance(valor, (int, float)):
                if float(valor) > 0:
                    preenchidos.append(nome)
                else:
                    faltantes.append(nome)
            elif str(valor).strip():
                preenchidos.append(nome)
            else:
                faltantes.append(nome)

        return preenchidos, faltantes

    async def _dump_bruto_campos_faltantes(self, page: Page, body_texto: str, faltantes: List[str]) -> None:
        """Imprime HTML/texto bruto dos campos que não foram extraidos."""
        if not faltantes:
            return

        print("    [DUMP] Iniciando dump bruto dos campos faltantes")

        mapas = {
            "valor_unitario": (
                '.preco-unitario .valor, .price .unit, [data-price="unit"], .product-price, .valor-avulso, .preco-avulso, .price-unit, .price-current, .valor-produto',
                [r"valor unit[áa]rio", r"pre[çc]o unit[áa]rio", r"unit[áa]rio", r"R\$"]
            ),
            "valor_caixa": (
                '.preco-caixa .valor, .price .box, [data-price="box"], .valor-caixa, .preco-caixa-master, .price-box, .price-pack, .valor-pacote',
                [r"valor da caixa", r"valor por caixa", r"pre[çc]o da caixa", r"pre[çc]o por caixa", r"caixa"]
            ),
            "qtd_caixa_master": (
                '.caixa-master .qtd, .box-quantity, [data-qty], .quantidade-caixa, .qtd-caixa-master, .box-qtd, .pack-quantity',
                [r"caixa master", r"qtd\.\s*caixa", r"quantidade da caixa", r"embalagem c/", r"pack"]
            ),
            "qtd_minima": (
                '.qtd-minima, .multiplo, .minimo-compra, [data-min], .minimum-qty, .min-qty',
                [r"quantidade m[íi]nima", r"m[íi]nimo de compra", r"pedido m[íi]nimo", r"qtd\.\s*m[íi]nima"]
            ),
            "ean13": (
                '.ean, [data-ean], .codigo-ean, .product-ean, .ean13, .barcode',
                [r"ean", r"ean13", r"c[óo]digo de barras", r"barcode"]
            ),
            "descricao_completa": (
                '.descricao, .informacoes, .sobre-produto, .product-description, .description, .product-info',
                [r"descri[çc][ãa]o", r"sobre o produto", r"informa[çc][õo]es"]
            ),
            "url_imagem": (
                '.imagem-principal img, .foto-principal img, .main-image img, .product-image img, img[alt*="produto" i], img[loading="eager"]',
                [r"img", r"imagem", r"foto"]
            ),
            "ficha_tecnica": (
                '.ficha-tecnica, .especificacoes, .detalhes, [class*="ficha"], .product-specs, .specs, .specification, .technical-sheet',
                [r"ficha t[ée]cnica", r"especifica[çc][õo]es", r"detalhes", r"dimens[õo]es", r"peso"]
            ),
        }

        for campo in faltantes:
            if campo in mapas:
                seletor, padroes = mapas[campo]
                await self._dump_bruto_selector(page, campo, seletor)
                trecho = self._trecho_contexto(body_texto, padroes)
                if trecho:
                    print(f"    [DUMP] {campo} :: contexto do body: {trecho[:1500]}")

        print("    [DUMP] Fim do dump bruto")

    async def _dump_bruto_selector(self, page: Page, nome: str, seletor: str, limite: int = 2) -> None:
        """Imprime o HTML e o texto bruto dos primeiros elementos encontrados para um seletor CSS."""
        try:
            locator = page.locator(seletor)
            total = await locator.count()
            print(f"    [DUMP] {nome} :: seletor='{seletor}' :: matches={total}")

            if total <= 0:
                return

            try:
                textos = await locator.all_inner_texts()
            except Exception:
                textos = []

            try:
                htmls = await locator.evaluate_all(
                    f"(els) => els.slice(0, {limite}).map(el => el.outerHTML)"
                )
            except Exception:
                htmls = []

            total_exibir = min(limite, total)
            for indice in range(total_exibir):
                texto = textos[indice] if indice < len(textos) else ""
                html = htmls[indice] if indice < len(htmls) else ""
                print(f"      - item {indice + 1} texto: {(texto or '').strip()[:600]}")
                print(f"      - item {indice + 1} html : {(html or '').strip()[:1200]}")
        except Exception as e:
            print(f"    [DUMP-ERRO] {nome}: {e}")
    
    def consultar_offline(self, apenas_validos: bool = True) -> List[ProdutoClink]:
        """Consulta produtos do cache sem acessar o site."""
        produtos = []
        if self.cache is None:
            log.warning("Cache nao configurado - consulta offline retornou vazio")
            return produtos
        
        try:
            for produto in self.cache.iter_records(apenas_ativos=apenas_validos):
                produtos.append(produto)
            log.info(f"Consulta offline retornou {len(produtos)} produtos do cache")
        except Exception as erro:
            log.error(f"Erro ao consultar cache offline: {erro}")
        
        return produtos

    def verificar_cache(self) -> dict:
        """Mostra estatisticas do cache sem coletar."""
        if self.cache is None:
            return {"erro": "Cache nao configurado"}
        
        stats = self.cache.estatisticas()
        print("\n" + "="*50)
        print("ESTATISTICAS DO CACHE")
        print("="*50)
        print(f"Total de registros:    {stats['total']}")
        print(f"Produtos ativos:       {stats['ativos']}")
        print(f"Produtos inativos:     {stats['inativos']}")
        print(f"Produtos stale (>24h):   {stats['stale']}")
        print(f"Produtos validos:      {stats['validos']}")
        print(f"TTL configurado:       {stats['ttl_horas']} horas")
        print("="*50)
        return stats

    async def _fazer_login(self, page: Page) -> bool:
        """Executa login no site Clink usando seletores otimizados."""
        try:
            await page.goto(self.URL_LOGIN, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_selector(SELETORES["login"]["campo_usuario"], timeout=10000)
            
            login_cfg = SELETORES["login"]
            
            # Clica em "Faca seu login" se necessario
            try:
                await page.click(login_cfg["texto_acionar_login"], timeout=3000)
                log.info("Clicou em acionar login")
                await page.wait_for_timeout(500)
            except:
                pass
            
            # Preenche campo de usuario (primeiro que encontrar)
            try:
                await page.locator(login_cfg["campo_usuario"]).first.fill(self.usuario)
                log.info("Usuario preenchido")
            except Exception as e:
                log.error(f"Erro ao preencher usuario: {e}")
                return False
            
            # Preenche campo de senha
            try:
                await page.locator(login_cfg["campo_senha"]).first.fill(self.senha)
                log.info("Senha preenchida")
            except Exception as e:
                log.error(f"Erro ao preencher senha: {e}")
                return False
            
            # Clica no botao de entrar ou pressiona Enter
            try:
                await page.locator(login_cfg["botao_entrar"]).first.click(timeout=3000)
                log.info("Botao clicado")
            except:
                # Fallback: pressiona Enter no campo de senha
                await page.locator(login_cfg["campo_senha"]).first.press("Enter")
                log.info("Enter pressionado no campo senha")
            
            # Aguarda navegacao completar
            await page.wait_for_load_state("domcontentloaded", timeout=9000)
            
            # Verifica se login funcionou
            sucesso = "cliente/entrar" not in page.url
            if sucesso:
                log.info(f"Login realizado! URL: {page.url}")
            else:
                log.error("Login falhou - ainda na pagina de login")
                
            return sucesso
            
        except Exception as e:
            log.error(f"Falha no login: {e}")
            return False

    async def _coletar_urls_produtos(self, page: Page, limite: Optional[int] = None) -> List[str]:
        """Navega para Todas as categorias e coleta URLs de produtos."""
        urls = []
        urls_vistos = set()
        try:
            # Clica em "Todas as categorias" no menu
            print("    Procurando link 'Todas as categorias'...")
            seletores_todas_categorias = 'text="Todas as categorias", span:has-text("Todas as categorias"), .main-menu__list-item-link-label:has-text("Todas"), a:has-text("Todas as categorias")'
            
            try:
                await page.click(seletores_todas_categorias, timeout=5000)
                print("    Clicou em 'Todas as categorias'")
                # Aguarda pagina carregar via elemento
                await page.wait_for_selector(SELETORES["categorias"]["links_produtos"], timeout=15000)
            except:
                print("    [AVISO] Nao encontrou link, tentando URL direta...")
                await page.goto(f"{self.URL_BASE}/categorias", wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_selector(SELETORES["categorias"]["links_produtos"], timeout=15000)

            pagina_atual = 1
            while True:
                # Extrai todos os links de produtos da pagina atual
                links = await page.eval_on_selector_all(
                    SELETORES["categorias"]["links_produtos"],
                    "elements => elements.map(e => e.href)"
                )
                novos_links = 0
                for url in links:
                    if url.startswith(self.URL_BASE) and url not in urls_vistos:
                        urls_vistos.add(url)
                        urls.append(url)
                        novos_links += 1
                        if limite and len(urls) >= limite:
                            print(f"    [OK] Limite de {limite} URLs atingido durante a paginação")
                            return urls

                print(f"    [OK] Pagina {pagina_atual}: {novos_links} novos links, {len(urls)} acumulados")

                # Verifica se existe próxima página navegando direto pela URL
                # (links de paginação têm href="javascript:void(0)")
                proxima_pagina = pagina_atual + 1
                url_proxima = f"{self.URL_BASE}/categorias?pagina={proxima_pagina}"
                
                # Tenta navegar para próxima página
                try:
                    await page.goto(url_proxima, wait_until="domcontentloaded", timeout=30000)
                    await page.wait_for_selector(SELETORES["categorias"]["links_produtos"], timeout=15000)
                    
                    # Verifica se realmente mudou de página (tem produtos diferentes)
                    links_teste = await page.eval_on_selector_all(
                        SELETORES["categorias"]["links_produtos"],
                        "elements => elements.slice(0, 3).map(e => e.href)"
                    )
                    
                    # Se os primeiros links são iguais aos da página anterior, terminou
                    if links_teste and all(url in urls_vistos for url in links_teste[:3] if url):
                        log.info(f"Página {proxima_pagina} tem mesmos produtos - paginação completa")
                        break
                        
                    pagina_atual = proxima_pagina
                    
                except Exception as erro_nav:
                    log.debug(f"Fim da paginação na página {pagina_atual}: {erro_nav}")
                    break

            print(f"    [OK] Encontrados {len(urls)} produtos")
            
        except Exception as e:
            print(f"    [ERRO] {e}")
            log.error(f"Erro ao coletar URLs: {e}")
        
        return urls

    def _extrair_codigo_da_url(self, url: str) -> str:
        """Extrai o codigo SKU da URL do produto."""
        partes = url.split("-")
        for parte in partes:
            if parte.startswith("ck") and parte[2:].isdigit():
                return parte.upper()
        return ""

    def _extrair_numero(self, texto: str) -> float:
        """Extrai numero de texto, convertendo virgula para ponto."""
        if not texto:
            return 0.0
        numeros = re.findall(r'[\d.,]+', texto.replace('.', '').replace(',', '.'))
        if numeros:
            try:
                return float(numeros[0].replace(',', '.'))
            except:
                return 0.0
        return 0.0

    def _remover_acentos(self, texto: str) -> str:
        """Normaliza texto removendo acentos para comparacoes de rótulos."""
        if not texto:
            return ""
        return unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode("ASCII")

    def _converter_para_cm(self, valor: float, unidade: str = "cm") -> float:
        """Converte medidas para centimetros."""
        unidade = unidade.lower().strip()
        if unidade in ["m", "metros", "meter"]:
            return valor * 100
        elif unidade in ["mm", "milimetros", "millimeter"]:
            return valor / 10
        return valor

    def _converter_para_kg(self, valor: float, unidade: str = "kg") -> float:
        """Converte pesos para quilogramas."""
        unidade = unidade.lower().strip()
        if unidade in ["g", "grama", "gramas"]:
            return valor / 1000
        return valor

    def _extrair_medida(self, texto: str) -> tuple:
        """Extrai valor e unidade de medida do texto."""
        if not texto:
            return (0.0, "cm")
        match = re.search(r'(\d+[.,]?\d*)\s*(cm|mm|m)?', texto.lower())
        if match:
            valor = float(match.group(1).replace(',', '.'))
            unidade = match.group(2) or "cm"
            return (valor, unidade)
        return (0.0, "cm")

    def _parse_ficha_tecnica(self, texto: str, produto: ProdutoClink) -> ProdutoClink:
        """Parseia texto da ficha tecnica e preenche produto."""
        if not texto:
            return produto

        texto_normalizado = re.sub(r"\r", "\n", texto)
        linhas = [re.sub(r"\s+", " ", linha).strip() for linha in texto_normalizado.split("\n") if linha.strip()]

        for indice, linha in enumerate(linhas):
            separador = ":" if ":" in linha else ("-" if " - " in linha else "")
            if separador:
                chave, valor = linha.split(separador, 1)
            else:
                chave, valor = linha, linha

                if indice + 1 < len(linhas):
                    proxima_linha = linhas[indice + 1].strip()
                    chave_separada = self._remover_acentos(chave).lower().strip()
                    if chave_separada in {
                        "categoria",
                        "ean",
                        "ean13",
                        "codigo de barras",
                        "codigo de barras da caixa",
                        "tipo de embalagem",
                        "cubagem",
                    } and proxima_linha:
                        valor = proxima_linha

            chave_norm = self._remover_acentos(chave).lower().strip()
            valor_norm = self._remover_acentos(valor).lower().strip()
            fonte_numero = valor if valor.strip() else linha

            if "peso liquido" in chave_norm:
                valor_num = self._extrair_numero(fonte_numero)
                unidade = "g" if re.search(r"\bg\b|grama", valor_norm) and not re.search(r"kg", valor_norm) else "kg"
                valor_num = self._converter_para_kg(valor_num, unidade)
                if not any(token in chave_norm for token in ("caixa", "master", "embalagem")) and valor_num > 0:
                    produto.peso_liquido_produto = valor_num
            elif "altura" in chave_norm:
                v, u = self._extrair_medida(fonte_numero)
                valor_cm = self._converter_para_cm(v, u)
                if any(token in chave_norm for token in ("caixa", "master", "embalagem")):
                    if valor_cm > 0:
                        produto.altura_caixa = valor_cm
                elif valor_cm > 0:
                    produto.altura_produto = valor_cm
            elif "largura" in chave_norm:
                v, u = self._extrair_medida(fonte_numero)
                valor_cm = self._converter_para_cm(v, u)
                if any(token in chave_norm for token in ("caixa", "master", "embalagem")):
                    if valor_cm > 0:
                        produto.largura_caixa = valor_cm
                elif valor_cm > 0:
                    produto.largura_produto = valor_cm
            elif "comprimento" in chave_norm:
                v, u = self._extrair_medida(fonte_numero)
                valor_cm = self._converter_para_cm(v, u)
                if any(token in chave_norm for token in ("caixa", "master", "embalagem")):
                    if valor_cm > 0:
                        produto.comprimento_caixa = valor_cm
                elif valor_cm > 0:
                    produto.comprimento_produto = valor_cm
            elif "cubagem" in chave_norm:
                valor_num = self._extrair_numero(fonte_numero)
                if valor_num > 0:
                    produto.cubagem_caixa = valor_num
            elif "cor" in chave_norm and not produto.cor:
                produto.cor = valor.strip()
            elif "tipo de embalagem" in chave_norm or ("embalagem" in chave_norm and "peso" not in chave_norm):
                if not produto.tipo_embalagem:
                    produto.tipo_embalagem = valor.strip()
            elif "material" in chave_norm and not produto.material:
                produto.material = valor.strip()
            elif "ean" in chave_norm or "codigo de barras" in chave_norm:
                codigo = re.sub(r"\D", "", valor)
                if not codigo:
                    codigo = valor.strip()
                if "caixa" in chave_norm:
                    if codigo:
                        produto.codigo_barras_caixa = codigo
                elif codigo:
                    produto.ean13 = codigo
            elif ("quantidade" in chave_norm or "qtd" in chave_norm or "multiplo" in chave_norm) and any(token in chave_norm for token in ("caixa", "master")):
                valor_num = int(self._extrair_numero(fonte_numero))
                if valor_num > 0:
                    produto.qtd_caixa_master = valor_num
        texto_busca = self._remover_acentos(f"{produto.titulo} {texto_normalizado}")

        if produto.altura_produto <= 0 and produto.largura_produto <= 0 and produto.comprimento_produto <= 0:
            match_dim = re.search(
                r"(\d+[.,]?\d*)\s*(cm|mm|m)\s*x\s*(\d+[.,]?\d*)\s*(cm|mm|m)\s*x\s*(\d+[.,]?\d*)\s*(cm|mm|m)",
                texto_busca,
                re.IGNORECASE,
            )
            if match_dim:
                medidas = [
                    self._converter_para_cm(self._extrair_numero(match_dim.group(1)), match_dim.group(2)),
                    self._converter_para_cm(self._extrair_numero(match_dim.group(3)), match_dim.group(4)),
                    self._converter_para_cm(self._extrair_numero(match_dim.group(5)), match_dim.group(6)),
                ]
                if medidas[0] > 0:
                    produto.altura_produto = medidas[0]
                if medidas[1] > 0:
                    produto.largura_produto = medidas[1]
                if medidas[2] > 0:
                    produto.comprimento_produto = medidas[2]

        if produto.peso_liquido_produto <= 0:
            match_peso = re.search(
                r"peso liquido(?: do)?(?: produto)?\s*[:\-]?\s*([\d.,]+)\s*(kg|g)?",
                texto_busca,
                re.IGNORECASE,
            )
            if match_peso:
                unidade = match_peso.group(2) or "kg"
                produto.peso_liquido_produto = self._converter_para_kg(self._extrair_numero(match_peso.group(1)), unidade)

        if produto.cubagem_caixa <= 0:
            match_cubagem = re.search(
                r"cubagem(?: da)?(?: caixa)?\s*[:\-]?\s*([\d.,]+)",
                texto_busca,
                re.IGNORECASE,
            )
            if match_cubagem:
                produto.cubagem_caixa = self._extrair_numero(match_cubagem.group(1))

        if not produto.tipo_embalagem:
            match_embalagem = re.search(
                r"tipo de embalagem\s*[:\-]?\s*(.+?)(?:\s{2,}|$|categoria|codigo de barras|ean|cubagem)",
                texto_busca,
                re.IGNORECASE,
            )
            if match_embalagem:
                produto.tipo_embalagem = match_embalagem.group(1).strip(" :-\n\t")

        if not produto.categoria:
            match_categoria = re.search(
                r"categoria\s*[:\-]?\s*(.+?)(?:\s{2,}|$|codigo de barras|ean|tipo de embalagem|cubagem)",
                texto_busca,
                re.IGNORECASE,
            )
            if match_categoria:
                produto.categoria = match_categoria.group(1).strip(" :-\n\t")

        if not produto.codigo_barras_caixa:
            match_codigo = re.search(
                r"codigo de barras(?: da caixa)?\s*[:\-]?\s*([0-9\s\-]{8,32})",
                texto_busca,
                re.IGNORECASE,
            )
            if match_codigo:
                produto.codigo_barras_caixa = re.sub(r"\D", "", match_codigo.group(1))

        if produto.altura_caixa <= 0:
            match_altura = re.search(r"altura(?: da| do)?(?: caixa| embalagem| master)?\s*[:\-]?\s*([\d.,]+)\s*(cm|mm|m)?", texto_busca, re.IGNORECASE)
            if match_altura:
                produto.altura_caixa = self._converter_para_cm(self._extrair_numero(match_altura.group(1)), match_altura.group(2) or "cm")
        if produto.largura_caixa <= 0:
            match_largura = re.search(r"largura(?: da| do)?(?: caixa| embalagem| master)?\s*[:\-]?\s*([\d.,]+)\s*(cm|mm|m)?", texto_busca, re.IGNORECASE)
            if match_largura:
                produto.largura_caixa = self._converter_para_cm(self._extrair_numero(match_largura.group(1)), match_largura.group(2) or "cm")
        if produto.comprimento_caixa <= 0:
            match_comprimento = re.search(r"comprimento(?: da| do)?(?: caixa| embalagem| master)?\s*[:\-]?\s*([\d.,]+)\s*(cm|mm|m)?", texto_busca, re.IGNORECASE)
            if match_comprimento:
                produto.comprimento_caixa = self._converter_para_cm(self._extrair_numero(match_comprimento.group(1)), match_comprimento.group(2) or "cm")

        return produto

    async def _extrair_produto(self, page: Page, url: str) -> Optional[ProdutoClink]:
        """Extrai dados completos de um produto."""
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            # Espera inteligente pelos blocos principais da página
            await page.wait_for_selector("h1", timeout=10000)

            # Expande Informações do produto antes de capturar a descrição
            try:
                await self._expandir_informacoes_produto(page)
            except:
                pass

            texto_informacoes = ""
            try:
                texto_informacoes = await page.locator("body").inner_text(timeout=5000)
            except:
                try:
                    texto_informacoes = await page.text_content("body") or ""
                except:
                    texto_informacoes = ""

            # Expande a aba Especificações antes de ler o texto bruto da página
            try:
                await self._expandir_especificacoes(page)
            except:
                pass
            
            produto = ProdutoClink()
            produto.url_produto = url
            produto.codigo_produto = self._extrair_codigo_da_url(url)

            # Texto bruto da página para fallback de extração
            body_texto = ""
            try:
                body_texto = await page.locator("body").inner_text(timeout=5000)
            except:
                try:
                    body_texto = await page.text_content("body") or ""
                except:
                    body_texto = ""
            
            # Titulo
            try:
                produto.titulo = (await self._obter_texto_primeiro(page, "h1", timeout=5000)).strip()
            except:
                pass
            
            # Preco do produto
            try:
                texto = await self._obter_texto_primeiro(page, 'span.f1-box-price__price', timeout=4000)
                if texto:
                    valor = self._extrair_numero(texto)
                    if valor > 0:
                        produto.valor_unitario = valor
                if produto.valor_unitario <= 0:
                    produto.valor_unitario = self._extrair_valor_monetario_por_rotulo(
                        body_texto,
                        [r"Vendido em m[úu]ltiplos de", r"Vendido em multiplos de"]
                    )
            except:
                pass
            
            # Quantidade minima vendida
            try:
                match_qtd = re.search(
                    r"Vendido em m[úu]ltiplos de\s*(\d+)\s*R\$\s*([\d.,]+)",
                    body_texto,
                    re.IGNORECASE,
                )
                if match_qtd:
                    produto.qtd_minima = int(match_qtd.group(1))
                    if produto.valor_unitario <= 0:
                        produto.valor_unitario = self._extrair_numero(match_qtd.group(2))
                elif produto.qtd_minima <= 0:
                    produto.qtd_minima = int(self._extrair_numero_por_rotulo(
                        body_texto,
                        [r"Vendido em m[úu]ltiplos de", r"Vendido em multiplos de"]
                    ))
            except:
                pass

            # Valor por caixa e caixa master
            try:
                if produto.valor_caixa <= 0:
                    produto.valor_caixa = self._extrair_valor_monetario_por_rotulo(
                        body_texto,
                        [r"Valor por caixa"]
                    )
                if produto.qtd_caixa_master <= 0:
                    match_caixa = re.search(r"Caixa Master\s*:\s*(\d+)\s*Unidades?", body_texto, re.IGNORECASE)
                    if match_caixa:
                        produto.qtd_caixa_master = int(match_caixa.group(1))
                    else:
                        produto.qtd_caixa_master = int(self._extrair_numero_por_rotulo(body_texto, [r"Caixa Master"]))
            except:
                pass
            
            # Descricao completa do produto
            try:
                fonte_descricao = texto_informacoes or body_texto
                limites_descricao = [
                    "Especificações",
                    "Especificacoes",
                    "PAGUE COM",
                    "ATENDIMENTO",
                    "INSTITUCIONAL",
                    "MINHA CONTA",
                    "SITE SEGURO",
                ]
                for rotulo_inicio in (
                    "Informações do produto",
                    "Informacoes do produto",
                    "Mais sobre o Produto",
                    "Sobre o Produto",
                ):
                    produto.descricao_completa = self._extrair_bloco_entre_rotulos(
                        fonte_descricao,
                        rotulo_inicio,
                        limites_descricao
                    )
                    if produto.descricao_completa:
                        break
                if not produto.descricao_completa:
                    match_desc = re.search(
                        r"(?:Informa[cç][õo]es do produto|Informacoes do produto|Mais sobre o Produto|Sobre o Produto)\s*[:\-]?\s*(.+?)\s*(?:Especifica[cç][õo]es|Especificacoes|EAN13|EAN 13|EAN|$)",
                        fonte_descricao,
                        re.IGNORECASE | re.DOTALL,
                    )
                    if match_desc:
                        produto.descricao_completa = re.sub(r"\s+", " ", match_desc.group(1)).strip(" :-\n\t")
                if not produto.descricao_completa and fonte_descricao.strip():
                    produto.descricao_completa = re.sub(r"\s+", " ", fonte_descricao).strip()
            except:
                pass
            
            # Especificacoes / ficha tecnica
            try:
                especificacoes_texto = self._extrair_bloco_entre_rotulos(body_texto, "Especificações")
                if not especificacoes_texto:
                    match_specs = re.search(
                        r"Especifica[cç][õo]es\s*(.+)",
                        body_texto,
                        re.IGNORECASE | re.DOTALL,
                    )
                    if match_specs:
                        especificacoes_texto = match_specs.group(1)
                if especificacoes_texto:
                    produto = self._parse_ficha_tecnica(especificacoes_texto, produto)
            except:
                pass
            
            # EAN13 com fallback direto no texto da pagina
            try:
                if not produto.ean13:
                    produto.ean13 = self._extrair_ean13(body_texto)
            except:
                pass
            
            # Imagem principal
            try:
                img_selector = 'img.product-detail__large-image.js-product-detail__large-image, img.product-detail__large-image'
                for atributo in ('data-zoom-image', 'data-src', 'data-original', 'src'):
                    src = await self._obter_atributo_primeiro(page, img_selector, atributo)
                    if src:
                        produto.url_imagem = urljoin(self.URL_BASE, src)
                        break
                if not produto.url_imagem:
                    srcset = await self._obter_atributo_primeiro(page, img_selector, 'srcset')
                    if srcset:
                        primeiro_src = srcset.split(',')[0].strip().split(' ')[0].strip()
                        if primeiro_src:
                            produto.url_imagem = urljoin(self.URL_BASE, primeiro_src)
            except:
                pass
            
            # Fallbacks adicionais por seções reais do HTML
            try:
                if produto.qtd_minima == 0:
                    produto.qtd_minima = int(self._extrair_numero_por_rotulo(body_texto, [r"Vendido em múltiplos de", r"Vendido em multiplos de"]))
                if produto.valor_unitario <= 0:
                    produto.valor_unitario = self._extrair_valor_monetario_por_rotulo(body_texto, [r"Vendido em múltiplos de", r"Vendido em multiplos de"])
                if produto.valor_caixa <= 0:
                    produto.valor_caixa = self._extrair_valor_monetario_por_rotulo(body_texto, [r"Valor por caixa"])
                if not produto.ean13:
                    produto.ean13 = self._extrair_ean13(body_texto)
            except:
                pass

            preenchidos, faltantes = self._diagnosticar_completude(produto)
            print(f"    [DIAGNOSTICO] {len(preenchidos)}/{len(preenchidos) + len(faltantes)} campos principais preenchidos")
            if faltantes:
                print(f"    [DIAGNOSTICO] Faltando: {', '.join(faltantes)}")
                await self._dump_bruto_campos_faltantes(page, body_texto, faltantes)
            
            return produto
            
        except Exception as e:
            log.error(f"Erro ao extrair {url}: {e}")
            return None

    async def coletar_todos(self, limite: Optional[int] = None, headless: bool = False) -> List[ProdutoClink]:
        """Executa coleta completa: login -> URLs -> extração -> exportacao."""
        inicio_log = datetime.now()
        inicio_perf = time.perf_counter()
        print("\n" + "=" * 60)
        print("COLETOR CLINK v2 - INICIANDO")
        print("=" * 60)
        print(f"Modo: {'OCULTO' if headless else 'VISIVEL'}")
        print(f"Limite: {limite if limite is not None else 'ILIMITADO'} produtos")
        print(f"[TIME] Início: {inicio_log.strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60 + "\n")

        cache_mantidos = 0
        cache_atualizados = 0
        cache_fallback = 0
        novos = 0
        falhas = 0

        try:
            async with async_playwright() as p:
                print("[1/4] Iniciando navegador...")
                browser = await p.chromium.launch(headless=headless)
                context = await browser.new_context()
                page = await context.new_page()
                print("    [OK] Navegador iniciado\n")

                print("[2/4] Executando login...")
                login_ok = await self._fazer_login(page)
                if not login_ok:
                    print("    [FALHA] FALHA NO LOGIN")
                    await browser.close()
                    return []
                print("    [OK] Login realizado\n")

                print("[3/4] Coletando URLs...")
                urls = await self._coletar_urls_produtos(page, limite=limite)
                if not urls:
                    print("    [FALHA] NENHUM PRODUTO ENCONTRADO")
                    await browser.close()
                    return []

                if limite is not None:
                    urls = urls[:limite]
                print(f"    [OK] {len(urls)} produtos encontrados\n")

                print("[4/4] Extraindo dados...")

                workers_qtd = min(4, len(urls))
                print(f"    [INFO] Extração paralela com {workers_qtd} workers")

                fila_urls: asyncio.Queue = asyncio.Queue()
                for url in urls:
                    fila_urls.put_nowait(url)

                resultado_lock = asyncio.Lock()
                indice_lock = asyncio.Lock()
                proximo_indice = 0

                async def obter_indice() -> int:
                    nonlocal proximo_indice
                    async with indice_lock:
                        proximo_indice += 1
                        return proximo_indice

                async def processar_url(worker_id: int, worker_page: Page) -> None:
                    nonlocal cache_mantidos, cache_atualizados, cache_fallback, novos, falhas

                    while True:
                        try:
                            url = fila_urls.get_nowait()
                        except asyncio.QueueEmpty:
                            break

                        indice_atual = await obter_indice()
                        print(f"    [W{worker_id}] [{indice_atual}/{len(urls)}] {url.split('/')[-1][:40]}... ", end="", flush=True)

                        produto_cache = None
                        if self.cache is not None and not self.force_recollection:
                            produto_cache = self.cache.get(url, verificar_ttl=False)

                        produto_site = await self._extrair_produto(worker_page, url)

                        if produto_site is None:
                            if produto_cache is not None:
                                async with resultado_lock:
                                    self.produtos.append(produto_cache)
                                    cache_fallback += 1
                                print(f"[CACHE-FALLBACK] {produto_cache.codigo_produto}")
                            else:
                                async with resultado_lock:
                                    falhas += 1
                                print("[FALHA]")
                            continue

                        if produto_cache is not None and not self.force_recollection:
                            produto_final = produto_site.mesclar_com(produto_cache)
                            if produto_final.tem_mudancas_relevantes(produto_cache):
                                async with resultado_lock:
                                    self.produtos.append(produto_final)
                                    if self.cache:
                                        self._salvar_produto_cache(produto_final)
                                    cache_atualizados += 1
                                print(f"[ATUALIZADO] {produto_final.codigo_produto}")
                            else:
                                async with resultado_lock:
                                    self.produtos.append(produto_cache)
                                    cache_mantidos += 1
                                print(f"[CACHE] {produto_cache.codigo_produto}")
                        else:
                            async with resultado_lock:
                                self.produtos.append(produto_site)
                                if self.cache:
                                    self._salvar_produto_cache(produto_site)
                                novos += 1
                            print(f"[OK] {produto_site.codigo_produto}")

                pages_extracao = [await context.new_page() for _ in range(workers_qtd)]
                try:
                    tarefas = [
                        asyncio.create_task(processar_url(worker_id + 1, pages_extracao[worker_id]))
                        for worker_id in range(workers_qtd)
                    ]
                    await asyncio.gather(*tarefas)
                finally:
                    for page_extracao in pages_extracao:
                        try:
                            await page_extracao.close()
                        except:
                            pass

                await browser.close()

                print("\n" + "=" * 60)
                print(f"COLETA FINALIZADA: {len(self.produtos)} produtos")
                if self.cache:
                    print(f"  - {cache_mantidos} mantidos do cache")
                    print(f"  - {cache_atualizados} atualizados (valor/medidas)")
                    print(f"  - {cache_fallback} recuperados do cache por falha")
                    print(f"  - {novos} novos coletados")
                    print(f"  - {falhas} falhas")
                    print(f"  - Total no cache: {self.cache.count()}")
                print("=" * 60 + "\n")

                return self.produtos
        finally:
            fim_log = datetime.now()
            duracao_total = time.perf_counter() - inicio_perf
            velocidade_minuto = (len(self.produtos) / duracao_total * 60) if duracao_total > 0 else 0.0
            print(f"[TIME] Fim: {fim_log.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"[TIME] Duração total: {duracao_total:.2f}s")
            print(f"[TIME] Velocidade média: {velocidade_minuto:.2f} produtos/min")

    def exportar_planilha_fornecedor(self, pasta_saida: str = "dados/planilhas") -> str:
        """Exporta planilha CSV do fornecedor Clink com data no nome."""
        pasta = Path(pasta_saida)
        pasta.mkdir(exist_ok=True)
        
        from datetime import datetime
        data_atual = datetime.now().strftime("%Y-%m-%d")
        arquivo = pasta / f"fornecedor_clink_{data_atual}.csv"

        colunas = [
            "Fornecedor", "Codigo do produto (SKU Fornecedor)", "Titulo", "Descricao", "EAN13",
            "Valor Unitario (R$)", "Valor por Caixa (R$)", "Caixa Master (Qtd)", "Quantidade Minima",
            "Peso Liquido do Produto (kg)", "Peso Bruto do Produto (kg)",
            "Altura do Produto (cm)", "Largura do Produto (cm)", "Comprimento do Produto (cm)",
            "Peso Liquido da Caixa (kg)", "Peso Bruto da Caixa (kg)",
            "Altura da Caixa (cm)", "Largura da Caixa (cm)", "Comprimento da Caixa (cm)",
            "Cubagem da Caixa (m3)", "Cor", "Tipo de Embalagem", "Material", "Tributa IPI",
            "Codigo de Barras da Caixa", "Categoria", "URL do Produto", "URL da Imagem",
        ]

        with open(arquivo, 'w', newline='', encoding='utf-8-sig') as arquivo_csv:
            escritor = csv.writer(arquivo_csv, delimiter=';', quoting=csv.QUOTE_MINIMAL)
            escritor.writerow(colunas)

            for produto in self.produtos:
                escritor.writerow([
                    produto.fornecedor, produto.codigo_produto, produto.titulo,
                    produto.descricao_completa, produto.ean13,
                    produto.valor_unitario, produto.valor_caixa,
                    produto.qtd_caixa_master, produto.qtd_minima,
                    produto.peso_liquido_produto, produto.peso_bruto_produto,
                    produto.altura_produto, produto.largura_produto,
                    produto.comprimento_produto,
                    produto.peso_liquido_caixa, produto.peso_bruto_caixa,
                    produto.altura_caixa, produto.largura_caixa,
                    produto.comprimento_caixa, produto.cubagem_caixa,
                    produto.cor, produto.tipo_embalagem, produto.material,
                    produto.tributa_ipi,
                    produto.codigo_barras_caixa, produto.categoria,
                    produto.url_produto, produto.url_imagem,
                ])

        log.info(f"Planilha fornecedor exportada: {arquivo}")
        return str(arquivo)

    def exportar_planilha_consolidada(self, pasta_saida: str = "dados/planilhas") -> str:
        """Exporta planilha consolidada com todos os produtos."""
        pasta = Path(pasta_saida)
        pasta.mkdir(exist_ok=True)
        
        from datetime import datetime
        data_atual = datetime.now().strftime("%Y-%m-%d")
        arquivo = pasta / f"todos_produtos_{data_atual}.csv"

        colunas = [
            "Fornecedor", "Codigo do produto (SKU Fornecedor)", "Titulo", "Descricao", "EAN13",
            "Valor Unitario (R$)", "Valor por Caixa (R$)", "Caixa Master (Qtd)", "Quantidade Minima",
            "Peso Liquido do Produto (kg)", "Peso Bruto do Produto (kg)",
            "Altura do Produto (cm)", "Largura do Produto (cm)", "Comprimento do Produto (cm)",
            "Peso Liquido da Caixa (kg)", "Peso Bruto da Caixa (kg)",
            "Altura da Caixa (cm)", "Largura da Caixa (cm)", "Comprimento da Caixa (cm)",
            "Cubagem da Caixa (m3)", "Cor", "Tipo de Embalagem", "Material", "Tributa IPI",
            "Codigo de Barras da Caixa", "Categoria", "URL do Produto", "URL da Imagem",
        ]

        with open(arquivo, 'w', newline='', encoding='utf-8-sig') as arquivo_csv:
            escritor = csv.writer(arquivo_csv, delimiter=';', quoting=csv.QUOTE_MINIMAL)
            escritor.writerow(colunas)

            for produto in self.produtos:
                escritor.writerow([
                    produto.fornecedor, produto.codigo_produto, produto.titulo,
                    produto.descricao_completa, produto.ean13,
                    produto.valor_unitario, produto.valor_caixa,
                    produto.qtd_caixa_master, produto.qtd_minima,
                    produto.peso_liquido_produto, produto.peso_bruto_produto,
                    produto.altura_produto, produto.largura_produto,
                    produto.comprimento_produto,
                    produto.peso_liquido_caixa, produto.peso_bruto_caixa,
                    produto.altura_caixa, produto.largura_caixa,
                    produto.comprimento_caixa, produto.cubagem_caixa,
                    produto.cor, produto.tipo_embalagem, produto.material,
                    produto.tributa_ipi,
                    produto.codigo_barras_caixa, produto.categoria,
                    produto.url_produto, produto.url_imagem,
                ])

        log.info(f"Planilha consolidada exportada: {arquivo}")
        return str(arquivo)


def criar_coletor_do_env(cache: SQLiteCacheStore = None, force_recollection: bool = False) -> ColetorClink:
    """Factory: cria coletor usando credenciais do ambiente."""
    return ColetorClink(
        usuario=Senhas.CLINK_USER or "",
        senha=Senhas.CLINK_PASS or "",
        cache=cache,
        force_recollection=force_recollection
    )


# Script de execucao
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Coletor Clink v2 com cache SQLite")
    parser.add_argument("--offline", action="store_true", help="Consulta cache sem abrir navegador")
    parser.add_argument("--force", action="store_true", help="Forca recolecao ignorando cache")
    parser.add_argument("--stats", action="store_true", help="Mostra estatisticas do cache e sai")
    parser.add_argument("--limite", type=int, default=None, help="Limite de produtos (omitir para coletar todos)")
    parser.add_argument("--headless", action="store_true", help="Executa navegador em background")
    args = parser.parse_args()
    
    async def main():
        cache = None
        try:
            # Inicializa cache SQLite
            cache = SQLiteCacheStore(Path("dados/cache/cache_clink.db"), ttl_horas=24)
            
            if args.stats:
                # Modo: apenas estatisticas
                stats = cache.estatisticas()
                print("\n" + "="*50)
                print("ESTATISTICAS DO CACHE CLINK")
                print("="*50)
                print(f"Total de registros:    {stats['total']}")
                print(f"Produtos ativos:       {stats['ativos']}")
                print(f"Produtos inativos:     {stats['inativos']}")
                print(f"Produtos stale (>24h):   {stats['stale']}")
                print(f"Produtos validos:      {stats['validos']}")
                print(f"TTL configurado:       {stats['ttl_horas']} horas")
                print("="*50)
                return
            
            coletor = criar_coletor_do_env(cache=cache, force_recollection=args.force)
            
            if args.offline:
                # Modo: consulta offline (sem navegador)
                print("\n[ MODO OFFLINE - Consultando cache SQLite ]")
                produtos = coletor.consultar_offline(apenas_validos=True)
                
                if produtos:
                    print(f"\nExportando {len(produtos)} produtos do cache...")
                    coletor.exportar_planilha_fornecedor()
                    coletor.exportar_planilha_consolidada()
                    print("Planilhas geradas com sucesso!")
                else:
                    print("\nNenhum produto valido no cache.")
                    print("Execute sem --offline para coletar do site.")
            
            else:
                # Modo: coleta online (com navegador)
                modo = "FORCANDO RECOLECAO" if args.force else "COLETA NORMAL"
                print(f"\n[ {modo} ]")
                
                if args.force:
                    print("Ignorando cache - todos os produtos serao recolhidos do site")
                
                produtos = await coletor.coletar_todos(limite=args.limite, headless=args.headless)
                
                if produtos:
                    coletor.exportar_planilha_fornecedor()
                    coletor.exportar_planilha_consolidada()
                    print("\nProcesso concluido!")
                    print("Verifique a pasta 'planilhas' para os arquivos CSV.")
                else:
                    print("\nNenhum produto coletado.")
        finally:
            if cache is not None:
                try:
                    cache.close()
                    log.info("Cache SQLite fechado corretamente")
                except Exception as erro:
                    log.error(f"Erro ao fechar cache: {erro}")

    asyncio.run(main())
