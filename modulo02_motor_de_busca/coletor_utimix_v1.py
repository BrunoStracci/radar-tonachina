#!/usr/bin/env python3
"""
Coletor Utimix v1 - Baseado nos padrões Clink, Zeinimport e Emilar.
Extrai produtos do site Utimix (www.utimix.com.br) com cache incremental.

Modos de uso:
  python coletor_utimix_v1.py                  # Coleta completa
  python coletor_utimix_v1.py --limite 50       # Limita por categoria
  python coletor_utimix_v1.py --diagnostico     # Mapeia estrutura do site
  python coletor_utimix_v1.py --exportar-cache  # Gera CSV do cache existente
"""

import asyncio
import csv
import re
import sqlite3
import sys
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Set

from playwright.async_api import async_playwright, Page

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from modulo01_configuracoes.senhas_e_acessos import Senhas

BASE_URL = "https://www.utimix.com"
PASTA_PLANILHAS = ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "planilhas" / "utimix"
PASTA_CACHE = ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "cache"
ARQUIVO_CACHE = PASTA_CACHE / "cache_utimix.db"


# ---------------------------------------------------------------------------
# Dataclass do produto
# ---------------------------------------------------------------------------

@dataclass
class ProdutoUtimix:
    # Campos principais (ordem do CSV de saída)
    titulo: str = ""
    quantidade: str = ""       # Unidades por caixa / qtd mínima
    preco: str = ""            # Preço Unidade
    # Especificações técnicas (colunas separadas)
    peso: str = ""
    comprimento: str = ""
    largura: str = ""
    altura: str = ""
    dimensoes: str = ""        # Texto original completo
    inmetro: str = ""
    embalagem: str = ""
    composicao: str = ""
    tamanho: str = ""
    cor: str = ""
    contem: str = ""
    # Identificação
    url: str = ""
    imagem: str = ""           # URL da imagem
    codigo: str = ""
    codigo_barras: str = ""
    ncm: str = ""
    ipi: str = ""
    referencia: str = ""
    categoria: str = ""
    subcategoria: str = ""
    fornecedor: str = "Utimix"
    preco_promocional: str = ""
    descricao: str = ""
    unidade_caixa: str = ""
    data_atualizacao: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------------------
# Cache SQLite
# ---------------------------------------------------------------------------

class CacheUtimix:
    """Cache local SQLite para retomada após falhas e comparação de preços."""

    COLUNAS = [
        "codigo", "titulo", "quantidade", "preco", "preco_promocional",
        "peso", "comprimento", "largura", "altura", "dimensoes",
        "inmetro", "embalagem", "composicao", "tamanho", "cor", "contem",
        "url", "imagem", "codigo_barras", "ncm", "ipi", "referencia",
        "categoria", "subcategoria", "fornecedor", "descricao", "unidade_caixa",
        "data_atualizacao",
    ]

    def __init__(self, db_path: Path = ARQUIVO_CACHE):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):
        campos_sql = ", ".join(
            [f'"{c}" TEXT' for c in self.COLUNAS if c != "codigo"]
        )
        self.conn.execute(
            f'CREATE TABLE IF NOT EXISTS produtos ("codigo" TEXT PRIMARY KEY, {campos_sql})'
        )
        existing = {
            row[1] for row in self.conn.execute("PRAGMA table_info(produtos)").fetchall()
        }
        for col in self.COLUNAS:
            if col not in existing:
                self.conn.execute(f'ALTER TABLE produtos ADD COLUMN "{col}" TEXT')
        self.conn.commit()

    def get(self, codigo: str) -> Optional[ProdutoUtimix]:
        row = self.conn.execute(
            "SELECT * FROM produtos WHERE codigo = ?", (codigo,)
        ).fetchone()
        if row:
            return ProdutoUtimix(**{k: (row[k] or "") for k in row.keys() if k in ProdutoUtimix.__dataclass_fields__})
        return None

    def salvar(self, produto: ProdutoUtimix):
        data = produto.to_dict()
        data["data_atualizacao"] = datetime.now().isoformat()
        cols = [c for c in self.COLUNAS if c in data]
        quoted = ", ".join([f'"{c}"' for c in cols])
        placeholders = ", ".join(["?" for _ in cols])
        update = ", ".join([f'"{c}" = excluded."{c}"' for c in cols if c != "codigo"])
        self.conn.execute(
            f"INSERT INTO produtos ({quoted}) VALUES ({placeholders}) "
            f"ON CONFLICT(codigo) DO UPDATE SET {update}",
            tuple(data[c] for c in cols),
        )
        self.conn.commit()

    def preco_alterado(self, produto: ProdutoUtimix) -> bool:
        existente = self.get(produto.codigo)
        if existente is None:
            return False
        return existente.preco != produto.preco

    def eh_novo(self, produto: ProdutoUtimix) -> bool:
        return self.get(produto.codigo) is None

    def get_todos(self) -> List[ProdutoUtimix]:
        rows = self.conn.execute("SELECT * FROM produtos ORDER BY codigo").fetchall()
        return [
            ProdutoUtimix(**{k: (row[k] or "") for k in row.keys() if k in ProdutoUtimix.__dataclass_fields__})
            for row in rows
        ]

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]

    def fechar(self):
        self.conn.close()


# ---------------------------------------------------------------------------
# Coletor principal
# ---------------------------------------------------------------------------

class ColetorUtimix:

    def __init__(self, headless: bool = True):
        self.cache = CacheUtimix()
        self.produtos_coletados: List[ProdutoUtimix] = []
        self.novos = 0
        self.atualizados = 0
        self.sem_alteracao = 0
        self.headless = headless

    # ------------------------------------------------------------------
    # Login
    # ------------------------------------------------------------------

    async def login(self, page: Page) -> bool:
        print("\n[LOGIN] Iniciando autenticação no Utimix...")

        # Tenta detectar URL de login
        urls_login = [
            f"{BASE_URL}/login",
            f"{BASE_URL}/entrar",
            f"{BASE_URL}/minha-conta",
            f"{BASE_URL}/account/login",
            f"{BASE_URL}/cliente/entrar",
            f"{BASE_URL}/acesso",
        ]

        # Acessa homepage primeiro para detectar o link de login
        try:
            await page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(2000)

            # Procura link de login no menu
            seletores_link_login = [
                'a[href*="login"]',
                'a[href*="entrar"]',
                'a[href*="minha-conta"]',
                'a[href*="account"]',
                'a:has-text("Login")',
                'a:has-text("Entrar")',
                'a:has-text("Minha conta")',
                'a:has-text("Acesso")',
            ]
            for sel in seletores_link_login:
                try:
                    link = page.locator(sel).first
                    if await link.count() > 0:
                        href = await link.get_attribute("href")
                        if href:
                            print(f"  [INFO] Link de login encontrado: {href}")
                            await page.goto(
                                href if href.startswith("http") else BASE_URL + href,
                                wait_until="domcontentloaded",
                                timeout=20000,
                            )
                            await page.wait_for_timeout(2000)
                            break
                except:
                    continue
            else:
                # Força uma URL de login conhecida
                for url_login in urls_login:
                    try:
                        await page.goto(url_login, wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(1500)
                        if "404" not in await page.title():
                            break
                    except:
                        continue
        except Exception as e:
            print(f"  [AVISO] Erro ao acessar homepage: {e}")

        # Preenche formulário de login
        seletores_email = [
            'input[name="email"]',
            'input[type="email"]',
            'input[name="username"]',
            'input[name="login"]',
            'input[placeholder*="e-mail" i]',
            'input[placeholder*="email" i]',
            'input[placeholder*="usuário" i]',
            'input[id*="email" i]',
            'input[id*="login" i]',
        ]
        seletores_senha = [
            'input[type="password"]',
            'input[name="password"]',
            'input[name="senha"]',
            'input[placeholder*="senha" i]',
        ]
        seletores_botao = [
            'button[type="submit"]',
            'input[type="submit"]',
            'button:has-text("Entrar")',
            'button:has-text("Login")',
            'button:has-text("Acessar")',
            'button:has-text("Confirmar")',
            'a:has-text("Entrar")',
        ]

        email_preenchido = False
        for sel in seletores_email:
            try:
                el = page.locator(sel).first
                if await el.count() > 0:
                    await el.fill(Senhas.UTIMIX_USER)
                    print(f"  [OK] Email preenchido ({sel})")
                    email_preenchido = True
                    break
            except:
                continue

        if not email_preenchido:
            print("  [ERRO] Campo de email não encontrado")
            return False

        senha_preenchida = False
        for sel in seletores_senha:
            try:
                el = page.locator(sel).first
                if await el.count() > 0:
                    await el.fill(Senhas.UTIMIX_PASS)
                    print(f"  [OK] Senha preenchida ({sel})")
                    senha_preenchida = True
                    break
            except:
                continue

        if not senha_preenchida:
            print("  [ERRO] Campo de senha não encontrado")
            return False

        for sel in seletores_botao:
            try:
                el = page.locator(sel).first
                if await el.count() > 0:
                    await el.click()
                    print(f"  [OK] Botão clicado ({sel})")
                    break
            except:
                continue

        await page.wait_for_timeout(4000)
        url_atual = page.url.lower()

        if any(t in url_atual for t in ["login", "entrar", "acesso", "erro"]):
            # Verifica se há mensagem de erro
            try:
                erro = await page.query_selector(".alert-danger, .error, .mensagem-erro, [class*='error'], [class*='alert']")
                if erro:
                    msg = await erro.inner_text()
                    print(f"  [ERRO] Mensagem de login: {msg[:100]}")
            except:
                pass
            print("  [AVISO] Possível falha no login - continuando...")
            return False

        print(f"  [OK] Login realizado! URL atual: {url_atual[:80]}")
        return True

    # ------------------------------------------------------------------
    # Descoberta de categorias
    # ------------------------------------------------------------------

    async def explorar_categorias(self, page: Page) -> List[Dict]:
        """Descobre categorias/subcategorias do menu de navegação."""
        print("\n[CATEGORIAS] Mapeando estrutura de categorias...")

        await page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(2000)

        urls_encontradas: Set[str] = set()
        categorias: List[Dict] = []

        # Seletores de links de categoria comuns em plataformas B2B BR
        seletores_cat = [
            'nav a[href]',
            '.menu a[href]',
            '.nav a[href]',
            '.categories a[href]',
            '.categorias a[href]',
            '[class*="menu"] a[href]',
            '[class*="nav"] a[href]',
            '[class*="categor"] a[href]',
            'header a[href]',
            '.sidebar a[href]',
        ]

        for sel in seletores_cat:
            try:
                links = await page.locator(sel).all()
                for link in links:
                    try:
                        href = await link.get_attribute("href")
                        texto = (await link.inner_text()).strip()
                        if not href or not texto:
                            continue
                        url = href if href.startswith("http") else BASE_URL + href
                        if url in urls_encontradas:
                            continue
                        # Filtra links que parecem ser categorias (evita JS/ancora/externo)
                        if "#" in href or "javascript" in href.lower():
                            continue
                        if not url.startswith(BASE_URL):
                            continue
                        # No WooCommerce, categorias de produto ficam em /categoria/
                        # Aceita apenas URLs de categoria para evitar páginas de conta/info
                        if "/categoria/" not in href.lower() and "/category/" not in href.lower():
                            continue
                        # Limpa tags HTML do nome (ícones inline no menu)
                        nome_limpo = re.sub(r'<[^>]+>', '', texto).strip()
                        nome_limpo = re.sub(r'\s+', ' ', nome_limpo).strip()
                        if not nome_limpo:
                            continue
                        urls_encontradas.add(url)
                        categorias.append({"url": url, "nome": nome_limpo, "nivel": "menu"})
                    except:
                        continue
                if categorias:
                    break
            except:
                continue

        # Fallback: tenta /categorias ou /produtos
        if not categorias:
            for path in ["/categorias", "/produtos", "/catalog", "/loja"]:
                try:
                    url_cat = BASE_URL + path
                    await page.goto(url_cat, wait_until="domcontentloaded", timeout=15000)
                    await page.wait_for_timeout(1500)
                    links = await page.locator("a[href]").all()
                    for link in links:
                        href = await link.get_attribute("href")
                        texto = (await link.inner_text()).strip()
                        if href and texto and href.startswith("/") and href != path:
                            url = BASE_URL + href
                            if url not in urls_encontradas:
                                nome_limpo = re.sub(r'<[^>]+>', '', texto).strip()
                                nome_limpo = re.sub(r'\s+', ' ', nome_limpo).strip()
                                if not nome_limpo:
                                    continue
                                urls_encontradas.add(url)
                                categorias.append({"url": url, "nome": nome_limpo, "nivel": "auto"})
                    if categorias:
                        break
                except:
                    continue

        print(f"  [OK] {len(categorias)} categorias encontradas")
        for cat in categorias[:10]:
            print(f"    - {cat['nome']}: {cat['url'].replace(chr(0x2192), '->')}")
        if len(categorias) > 10:
            print(f"    ... e mais {len(categorias) - 10}")

        return categorias

    # ------------------------------------------------------------------
    # Coleta de URLs de produtos numa categoria
    # ------------------------------------------------------------------

    async def coletar_urls_categoria(
        self, page: Page, categoria: Dict, limite: Optional[int] = None
    ) -> List[Dict]:
        """Coleta URLs de produtos de uma categoria com paginação."""
        urls: Set[str] = set()
        produtos_info: List[Dict] = []
        pagina = 1

        seletores_produto_link = [
            # WooCommerce (padrão)
            'ul.products li.product a.woocommerce-LoopProduct-link',
            '.woocommerce-loop-product__link',
            'li.product a[href]:not([href*="/categoria/"]):not([href*="/category/"])',
            # Genéricos
            'a[href*="/produto/"]',
            'a[href*="/product/"]',
            '.product-item a[href]',
            '[class*="product-loop"] a[href]',
        ]

        seletores_proxima_pagina = [
            'a[rel="next"]',
            '.pagination a:has-text("Próxima")',
            '.pagination a:has-text(">")',
            '.paginacao a:has-text("Próxima")',
            'a[class*="next"]',
            'li.next a',
        ]

        while True:
            if limite and len(produtos_info) >= limite:
                break

            url_pagina = categoria["url"]
            if pagina > 1:
                # Tenta padrões comuns de paginação
                if "?" in url_pagina:
                    url_pagina += f"&page={pagina}"
                else:
                    url_pagina += f"?page={pagina}"

            for tentativa in range(3):
                try:
                    await page.goto(url_pagina, wait_until="domcontentloaded", timeout=25000)
                    await page.wait_for_timeout(2500)
                    break
                except Exception as e:
                    msg = str(e)
                    if tentativa < 2 and ("SUSPENDED" in msg or "FAILED" in msg or "TIMED_OUT" in msg):
                        print(f"    [RETRY {tentativa+1}] {url_pagina[:50]}...")
                        await page.wait_for_timeout(5000)
                    else:
                        print(f"    [ERRO] Página {pagina}: {msg[:80]}")
                        break
            else:
                break

            novos_pagina = 0
            for sel in seletores_produto_link:
                try:
                    links = await page.locator(sel).all()
                    if not links:
                        continue
                    for link in links:
                        href = await link.get_attribute("href")
                        if not href:
                            continue
                        url = href if href.startswith("http") else BASE_URL + href
                        if url in urls or not url.startswith(BASE_URL):
                            continue
                        # Aceita apenas URLs que parecem páginas de produto
                        if "/produto/" not in url and "/product/" not in url:
                            continue
                        urls.add(url)
                        novos_pagina += 1
                        produtos_info.append({
                            "url": url,
                            "categoria": categoria["nome"],
                        })
                    if novos_pagina > 0:
                        break
                except:
                    continue

            # Se nenhum seletor funcionou, tenta HTML direto com regex
            if novos_pagina == 0:
                try:
                    html = await page.content()
                    matches = re.findall(
                        r'href=["\'](' + re.escape(BASE_URL) + r'/(?:produto|product)/[^"\'>]+)["\']',
                        html
                    )
                    for url_match in matches:
                        url_m = url_match.split('?')[0].rstrip('/')
                        if url_m not in urls:
                            urls.add(url_m)
                            novos_pagina += 1
                            produtos_info.append({"url": url_m, "categoria": categoria["nome"]})
                except:
                    pass

            if novos_pagina == 0:
                break

            print(f"    [Página {pagina}] +{novos_pagina} produtos (total: {len(produtos_info)})")

            # Verifica se há próxima página
            tem_proxima = False
            for sel in seletores_proxima_pagina:
                try:
                    el = page.locator(sel).first
                    if await el.count() > 0:
                        tem_proxima = True
                        break
                except:
                    continue

            if not tem_proxima:
                break

            pagina += 1
            if pagina > 100:
                print(f"    [AVISO] Limite de 100 páginas atingido")
                break

        return produtos_info[:limite] if limite else produtos_info

    # ------------------------------------------------------------------
    # Extração de detalhes do produto
    # ------------------------------------------------------------------

    async def extrair_detalhes(self, page: Page, info: Dict) -> ProdutoUtimix:
        """Extrai todos os dados de uma página de produto."""
        produto = ProdutoUtimix(
            url=info["url"],
            categoria=info.get("categoria", ""),
        )

        for _tentativa in range(3):
            try:
                await page.goto(info["url"], wait_until="domcontentloaded", timeout=25000)
                await page.wait_for_timeout(2500)
                break
            except Exception as e:
                msg = str(e)
                if _tentativa < 2 and ("SUSPENDED" in msg or "FAILED" in msg or "TIMED_OUT" in msg):
                    await page.wait_for_timeout(5000)
                else:
                    print(f"    [ERRO detalhes goto] {info['url'][:60]}: {msg[:60]}")
                    return produto
        try:

            # --- 1. JSON-LD Schema.org (método principal) ---
            jsonld = await page.evaluate("""() => {
                const scripts = document.querySelectorAll('script[type="application/ld+json"]');
                for (const s of scripts) {
                    try {
                        const d = JSON.parse(s.textContent);
                        if (d['@type'] === 'Product') return d;
                        if (Array.isArray(d['@graph'])) {
                            const p = d['@graph'].find(x => x['@type'] === 'Product');
                            if (p) return p;
                        }
                    } catch(e) {}
                }
                return null;
            }""")

            if jsonld:
                produto.titulo = self._limpar_titulo((jsonld.get("name") or "").strip())
                if jsonld.get("description"):
                    produto.descricao = jsonld["description"][:600].strip()
                if jsonld.get("sku"):
                    produto.codigo = str(jsonld["sku"]).strip()
                if jsonld.get("offers"):
                    oferta = jsonld["offers"]
                    if isinstance(oferta, list):
                        oferta = oferta[0]
                    preco = oferta.get("price") or oferta.get("lowPrice")
                    if preco:
                        # Normaliza para formato BR (vírgula decimal)
                        preco_str = str(preco).replace(".", ",")
                        produto.preco = f"R$ {preco_str}"
                imagens = jsonld.get("image") or []
                if isinstance(imagens, str):
                    imagens = [imagens]
                elif isinstance(imagens, dict):
                    imagens = [imagens]
                if imagens:
                    img0 = imagens[0]
                    if isinstance(img0, dict):
                        img0 = img0.get("url") or img0.get("contentUrl") or ""
                    produto.imagem = str(img0).replace("\\/", "/")
                if jsonld.get("brand") and isinstance(jsonld["brand"], dict):
                    pass  # pode usar depois

            # --- 2. Título via HTML ---
            if not produto.titulo:
                for sel in [
                    # WooCommerce
                    "h1.product_title",
                    "h1.entry-title",
                    ".product_title",
                    # Genéricos
                    "h1.product-title", "h1.titulo-produto", "h1",
                    ".product-name h1", ".product-name", "[itemprop='name']",
                    "[class*='product-title']", "[class*='titulo']",
                ]:
                    try:
                        el = page.locator(sel).first
                        if await el.count() > 0:
                            texto = (await el.inner_text()).strip()
                            if texto:
                                produto.titulo = self._limpar_titulo(texto)
                                break
                    except:
                        continue

            # Fallback de título = <title> da página
            if not produto.titulo:
                t = await page.title()
                produto.titulo = self._limpar_titulo(
                    re.sub(r"\s*[|\-–]\s*Utimix.*", "", t, flags=re.IGNORECASE).strip()
                )

            # --- 3. Preço via HTML ---
            if not produto.preco:
                for sel in [
                    # WooCommerce
                    ".woocommerce-Price-amount bdi",
                    ".woocommerce-Price-amount",
                    ".price .amount",
                    "p.price",
                    # Genéricos
                    "[class*='preco']", "[class*='price']", ".valor",
                    "[itemprop='price']", ".product-price", ".regular-price",
                ]:
                    try:
                        el = page.locator(sel).first
                        if await el.count() > 0:
                            texto = (await el.inner_text()).strip()
                            m = re.search(r"R?\$?\s*([\d.,]+)", texto)
                            if m:
                                produto.preco = f"R$ {m.group(1)}"
                                break
                    except:
                        continue

            # Preço via atributo data
            if not produto.preco:
                try:
                    html = await page.content()
                    m = re.search(
                        r'(?:data-price|content)["\s=:]+["\']?([\d.,]{2,10})["\']?',
                        html, re.IGNORECASE
                    )
                    if m:
                        produto.preco = f"R$ {m.group(1)}"
                except:
                    pass

            # --- 4. Imagem principal via HTML ---
            if not produto.imagem:
                for sel in [
                    # WooCommerce
                    ".woocommerce-product-gallery__image img",
                    ".woocommerce-product-gallery img",
                    ".wp-post-image",
                    # Genéricos
                    ".product-image img", ".foto-produto img", ".swiper-slide img",
                    "[class*='product'] img", "img[itemprop='image']",
                    ".gallery img", "img.main", "img[data-src]",
                ]:
                    try:
                        el = page.locator(sel).first
                        if await el.count() > 0:
                            src = await el.get_attribute("data-src") or await el.get_attribute("src")
                            if src and not src.startswith("data:"):
                                produto.imagem = src if src.startswith("http") else BASE_URL + src
                                break
                    except:
                        continue

            # --- 4. Descrição completa ---
            if not produto.descricao:
                for sel in ['#tab-description', '.woocommerce-Tabs-panel--description', 
                            '.product-description', '[itemprop="description"]']:
                    try:
                        el = page.locator(sel).first
                        if await el.count() > 0:
                            texto = (await el.inner_text()).strip()
                            if len(texto) > 30:
                                produto.descricao = texto[:800]
                                break
                    except:
                        continue

            # --- 5. Código / SKU via HTML ---
            if not produto.codigo:
                texto_pagina = await page.inner_text("body")
                for padrao in [
                    r"(?:SKU|Cód\.?|Código|Ref\.?|Referência)\s*[:\-]?\s*([A-Z0-9\-]{3,20})",
                    r"(?:código do produto|product.?id)\s*[:\-]?\s*([A-Z0-9\-]{3,20})",
                ]:
                    m = re.search(padrao, texto_pagina, re.IGNORECASE)
                    if m:
                        produto.codigo = m.group(1).strip()
                        break

            # WooCommerce SKU via .sku
            if not produto.codigo:
                try:
                    el = page.locator(".sku").first
                    if await el.count() > 0:
                        sku = (await el.inner_text()).strip()
                        if sku:
                            produto.codigo = sku
                except:
                    pass

            # Fallback: usa parte final da URL como código
            if not produto.codigo:
                partes = info["url"].rstrip("/").split("/")
                produto.codigo = partes[-1][:30]

            # --- 6. Atributos WooCommerce via tabela de especificações ---
            try:
                atribs = await page.evaluate("""
                    () => {
                        const result = {};
                        // Tabela de atributos WooCommerce
                        document.querySelectorAll('.woocommerce-product-attributes tr').forEach(tr => {
                            const th = tr.querySelector('th');
                            const td = tr.querySelector('td');
                            if (th && td) result[th.innerText.trim()] = td.innerText.trim();
                        });
                        // Tabela de precos/quantidade (ex: "Quantidade | Preco Unidade")
                        document.querySelectorAll('table').forEach(tbl => {
                            const headers = Array.from(tbl.querySelectorAll('th')).map(h => h.innerText.trim().toLowerCase());
                            const hasQtd = headers.some(h => h.includes('quantidade') || h.includes('qtd'));
                            const hasPreco = headers.some(h => h.includes('pre') || h.includes('price'));
                            if (hasQtd && hasPreco) {
                                const rows = tbl.querySelectorAll('tbody tr, tr');
                                const dataRows = Array.from(rows).filter(r => r.querySelectorAll('td').length >= 2);
                                if (dataRows.length > 0) {
                                    const firstRow = dataRows[0];
                                    const cells = firstRow.querySelectorAll('td');
                                    result['__qtd_min__'] = cells[0].innerText.trim();
                                    result['__preco_tabela__'] = cells[1].innerText.trim();
                                    // Salva tabela completa
                                    result['__tabela_precos__'] = Array.from(dataRows).map(r => {
                                        const cs = r.querySelectorAll('td');
                                        return cs[0].innerText.trim() + ' | ' + cs[1].innerText.trim();
                                    }).join('; ');
                                }
                            }
                        });
                        // Aba de descricao completa
                        const descTab = document.querySelector('#tab-description, .woocommerce-Tabs-panel--description');
                        if (descTab) result['__descricao_aba__'] = descTab.innerText;
                        // Descricao curta WooCommerce
                        const shortDesc = document.querySelector('.woocommerce-product-details__short-description');
                        if (shortDesc) result['__descricao_curta__'] = shortDesc.innerText;
                        // Abas de informacoes adicionais
                        const addInfo = document.querySelector('#tab-additional_information, .woocommerce-Tabs-panel--additional_information');
                        if (addInfo) result['__info_adicional__'] = addInfo.innerText;
                        return result;
                    }
                """)
                if atribs:
                    self._aplicar_atributos_woo(produto, atribs)
            except:
                pass

            # --- 7. Fallback: extração via regex no texto da página ---
            try:
                texto = await page.inner_text("body")
                self._extrair_atributos(produto, texto)
            except:
                pass

            # --- Normalização final ---
            for campo in ("dimensoes", "comprimento", "largura", "altura"):
                v = getattr(produto, campo)
                if v:
                    setattr(produto, campo, v.replace("\u00d7", "x").replace("  ", " ").strip())

        except Exception as e:
            print(f"    [ERRO detalhes] {info['url'][:60]}: {e}")

        return produto

    # ------------------------------------------------------------------
    # Limpeza de título
    # ------------------------------------------------------------------

    @staticmethod
    def _limpar_titulo(titulo: str) -> str:
        """Remove sufixos de marketing do título (ex: 'no Atacado - Utimix Importadora')."""
        # Remove sufixos comuns do Utimix
        titulo = re.sub(
            r"\s*[-–|]\s*(?:no\s+[Aa]tacado\s*[-–]?\s*)?[Uu]timix.*$",
            "", titulo, flags=re.IGNORECASE
        ).strip()
        titulo = re.sub(
            r"\s+no\s+[Aa]tacado\s*$", "", titulo, flags=re.IGNORECASE
        ).strip()
        # Remove prefixos promocionais como "[OFERTA 🔥]", "[NOVO]", "[DESTAQUE]"
        titulo = re.sub(r"^\s*\[[^\]]{0,30}\]\s*", "", titulo).strip()
        # Remove emojis/símbolos decorativos iniciais (blocos Unicode não-alfanuméricos)
        titulo = re.sub(r"^[\U0001F000-\U0001FFFF\u2600-\u27BF\u2700-\u27BF]+\s*", "", titulo).strip()
        return titulo

    # ------------------------------------------------------------------
    # Extração de atributos via regex
    # ------------------------------------------------------------------

    def _aplicar_atributos_woo(self, produto: ProdutoUtimix, atribs: dict):
        """Aplica atributos extraídos da tabela WooCommerce ao produto."""
        mapa = {
            "peso": "peso", "peso do produto": "peso", "weight": "peso",
            "comprimento": "comprimento", "length": "comprimento",
            "largura": "largura", "width": "largura",
            "altura": "altura", "height": "altura",
            "dimens\u00f5es": "dimensoes", "dimensoes": "dimensoes", "dimensions": "dimensoes",
            "inmetro": "inmetro", "certificado inmetro": "inmetro",
            "embalagem": "embalagem", "tipo de embalagem": "embalagem",
            "composi\u00e7\u00e3o": "composicao", "composicao": "composicao", "material": "composicao",
            "tamanho": "tamanho", "size": "tamanho",
            "cor": "cor", "color": "cor",
            "ean": "codigo_barras", "codigo de barras": "codigo_barras", "gtin": "codigo_barras",
            "ncm": "ncm",
            "ipi": "ipi",
            "quantidade": "quantidade", "quantidade por caixa": "quantidade",
            "unidades por caixa": "quantidade",
            "refer\u00eancia": "referencia", "referencia": "referencia", "sku": "codigo",
        }

        valores_invalidos = {"n\u00e3o aplic\u00e1vel", "n/a", "-", ""}
        for chave_raw, valor in atribs.items():
            if chave_raw.startswith("__"):
                continue
            chave = chave_raw.lower().strip()
            campo = mapa.get(chave)
            if campo and not getattr(produto, campo):
                val_limpo = valor.strip().replace("\u00d7", "x")[:150]
                if val_limpo.lower() in valores_invalidos:
                    continue
                setattr(produto, campo, val_limpo)

        # --- Tabela de preços: extrai qtd mínima e preço ---
        qtd_min_raw = atribs.get("__qtd_min__", "")
        if qtd_min_raw and not produto.quantidade:
            # "10 - 59" -> "10", "144+" -> "144"
            m = re.match(r"(\d+)", qtd_min_raw.strip())
            if m:
                produto.quantidade = m.group(1)
        # Se não tem tabela de preços mas tem preço, é venda unitária
        if not produto.quantidade and produto.preco:
            produto.quantidade = "1"
        preco_tab = atribs.get("__preco_tabela__", "")
        if preco_tab and not produto.preco:
            m = re.search(r"R?\$?\s*([\d,\.]+)", preco_tab)
            if m:
                produto.preco = f"R$ {m.group(1).replace('.', ',')}"

        # --- Desmembra Dimensões em campos individuais ---
        dim_val = atribs.get("Dimens\u00f5es") or atribs.get("Dimensoes") or atribs.get("Dimensions") or ""
        dim_val = dim_val.replace("\u00d7", "x")
        if dim_val:
            if not produto.dimensoes:
                produto.dimensoes = dim_val
            # Tenta C x L x A (3 valores)
            m3 = re.match(r"([\d,\.]+)\s*(?:cm|mm|m)?\s*x\s*([\d,\.]+)\s*(?:cm|mm|m)?\s*x\s*([\d,\.]+)\s*(cm|mm|m)", dim_val, re.IGNORECASE)
            if m3:
                if not produto.comprimento: produto.comprimento = f"{m3.group(1)} {m3.group(4)}"
                if not produto.largura:     produto.largura     = f"{m3.group(2)} {m3.group(4)}"
                if not produto.altura:      produto.altura      = f"{m3.group(3)} {m3.group(4)}"
            else:
                # C x L (2 valores)
                m2 = re.match(r"([\d,\.]+)\s*(?:cm|mm|m)?\s*x\s*([\d,\.]+)\s*(cm|mm|m)", dim_val, re.IGNORECASE)
                if m2:
                    if not produto.comprimento: produto.comprimento = f"{m2.group(1)} {m2.group(3)}"
                    if not produto.largura:     produto.largura     = f"{m2.group(2)} {m2.group(3)}"

        # Processa blocos de texto das abas
        for chave_bloco in ["__descricao_aba__", "__descricao_curta__", "__info_adicional__"]:
            bloco = atribs.get(chave_bloco, "")
            if bloco:
                self._extrair_atributos(produto, bloco)

    def _extrair_atributos(self, produto: ProdutoUtimix, texto: str):
        """Parseia atributos comuns a partir do texto bruto da página."""
        # Valor aprox. helper: "aproximadamente 1,2 kg" ou "1,2 kg" ou "1.2kg"
        _val = r"(?:aproximadamente\s+)?([\d][,\.\d]*)\s*"

        padroes_atrib = {
            "codigo_barras": [
                r"(?:EAN|GTIN|C[oó]digo\s+de\s+[Bb]arras)\s*[:\-]?\s*(\d{8,14})",
            ],
            "ncm": [
                r"NCM\s*[:\-]?\s*(\d[\d.]{6,10})",
            ],
            "ipi": [
                r"IPI\s*[:\-]?\s*([\d,\.]+)\s*%?",
            ],
            "inmetro": [
                r"[Ii][Nn][Mm][Ee][Tt][Rr][Oo]\s*[:\-]?\s*([^\n|]{2,80})",
                r"[Cc]ertificado\s+[Ii]nmetro\s*[:\-]?\s*([^\n|]{2,60})",
            ],
            "embalagem": [
                r"[Ee]mbalagem\s*:\s*([^\n|]{3,60})",
                r"[Tt]ipo\s+[Ee]mbalagem\s*:\s*([^\n|]{3,60})",
            ],
            "quantidade": [
                # Apenas da tabela de preços (não do body text)
                r"(?:^|\n)(?:[Qq]uantidade\s+(?:por\s+)?[Cc]aixa|[Cc]aixa\s+[Cc]om)\s*:\s*(\d+)",
            ],
            "unidade_caixa": [
                r"[Cc]aixa\s+[Cc]om\s+(\d+)\s+(?:unidades?|pç|peças?|und)",
            ],
            "composicao": [
                r"[Cc]omposi[çc][ãa]o\s*:\s*([^\n|]{3,80})",
                r"[Mm]aterial\s*:\s*([^\n|]{3,60})",
                r"[Ff]eito\s+(?:de|em|com)\s*:\s*([^\n|]{3,60})",
                r"[Ff]abricado\s+(?:em|de)\s*:\s*([^\n|]{3,60})",
                r"\bem\s+([Aa]ço\s+[Ii]nox|[Aa]ço|[Pp]lástico|[Mm]etal|[Aa]lumin[ií]o|[Vv]idro|[Mm]adeira|ABS|PP|PVC|Polipropileno|Poliestireno|Silicone|Borracha|Inox|Cerâmica|Alumínio)\b",
                r"\b([Pp]lástico\s+[A-Za-z]+|[Mm]etal|[Aa]ço|[Vv]idro|[Mm]adeira|ABS|PP|PVC|Alum[ií]nio|Cer[aâ]mica|Silicone|Borracha)\b",
                r"[Cc]onstru[ií][d]?o\s+[Ee]m\s+([A-Za-z\s]{3,30})(?:\n|\.|,|;|$)",
                r"[Ff]eito\s+[Ee]m\s+([A-Za-z\s]{3,30})(?:\n|\.|,|;|$)",
                r"[Dd]e\s+([A-Za-z\s]{3,25})(?:Pol[ií]mero|Resina|Termoplástico)",
                r"[Ss]uperf[ií]cie\s+[Ee]m\s+([A-Za-z\s]{3,25})(?:\n|\.|,|;|$)",
                r"[Aa]cabamento\s+[Ee]m\s+([A-Za-z\s]{3,25})(?:\n|\.|,|;|$)",
            ],
            "cor": [
                r"[Cc]or\s*:\s*([^\n|]{2,50})",
            ],
            "tamanho": [
                r"(?:^|\n)[Tt]amanho\s*:\s*([^\n|]{2,40})",
            ],
            "referencia": [
                r"[Rr]efer[eê]ncia\s*[:\-]?\s*([A-Z0-9\-\.]{2,20})",
            ],
        }

        for campo, padroes in padroes_atrib.items():
            if getattr(produto, campo):
                continue
            for padrao in padroes:
                m = re.search(padrao, texto, re.IGNORECASE)
                if m:
                    setattr(produto, campo, m.group(1).strip()[:150])
                    break

        # --- Medidas individuais (padrão "Rótulo: aprox. X cm") ---
        # Ex: "Comprimento: aproximadamente 35 cm"
        _dim_rotulos = {
            "comprimento": r"[Cc]omprimento\s*[:\-]?\s*" + _val + r"(cm|mm|m)\b",
            "largura":     r"[Ll]argura\s*[:\-]?\s*" + _val + r"(cm|mm|m)\b",
            "altura":      r"[Aa]ltura\s*[:\-]?\s*" + _val + r"(cm|mm|m)\b",
        }
        for campo, padrao in _dim_rotulos.items():
            if not getattr(produto, campo):
                m = re.search(padrao, texto, re.IGNORECASE)
                if m:
                    setattr(produto, campo, f"{m.group(1)} {m.group(2)}")

        # Monta dimensoes se tiver ao menos 2 dimensões individuais
        if not produto.dimensoes and sum(
            bool(getattr(produto, d)) for d in ("comprimento", "largura", "altura")
        ) >= 2:
            partes = []
            for d in ("comprimento", "largura", "altura"):
                v = getattr(produto, d)
                if v:
                    partes.append(f"{d[0].upper()}: {v}")
            produto.dimensoes = " | ".join(partes)

        # --- Medidas no formato CxLxA ---
        if not produto.dimensoes:
            padroes_medida = [
                r"(\d+[,.]?\d*)\s*(?:cm|mm)\s*[xX×]\s*(\d+[,.]?\d*)\s*(?:cm|mm)\s*[xX×]\s*(\d+[,.]?\d*)\s*(cm|mm)",
                r"(\d+[,.]?\d*)\s*[xX×]\s*(\d+[,.]?\d*)\s*[xX×]\s*(\d+[,.]?\d*)\s*(cm|mm|m)\b",
                r"(\d+[,.]?\d*)\s*(?:cm|mm)\s*[xX×]\s*(\d+[,.]?\d*)\s*(cm|mm)",
            ]
            for padrao in padroes_medida:
                m = re.search(padrao, texto, re.IGNORECASE)
                if m:
                    grupos = m.groups()
                    if len(grupos) >= 4:
                        if not produto.comprimento: produto.comprimento = f"{grupos[0]} {grupos[3]}"
                        if not produto.largura:     produto.largura     = f"{grupos[1]} {grupos[3]}"
                        if not produto.altura:      produto.altura      = f"{grupos[2]} {grupos[3]}"
                        produto.dimensoes = f"{grupos[0]} x {grupos[1]} x {grupos[2]} {grupos[3]}".replace("\u00d7", "x")
                    elif len(grupos) >= 3:
                        if not produto.largura:     produto.largura     = f"{grupos[0]} {grupos[2]}"
                        if not produto.comprimento: produto.comprimento = f"{grupos[1]} {grupos[2]}"
                        produto.dimensoes = f"{grupos[0]} x {grupos[1]} {grupos[2]}".replace("\u00d7", "x")
                    break

        # --- Peso ---
        if not produto.peso:
            m = re.search(
                r"[Pp]eso\s*(?:do\s+produto\s*)?[:\-]?\s*" + _val + r"(kg|g|gr)\b",
                texto, re.IGNORECASE
            )
            if m:
                produto.peso = f"{m.group(1)} {m.group(2).upper()}"

    # ------------------------------------------------------------------
    # Exportação CSV
    # ------------------------------------------------------------------

    def exportar_csv(self, produtos: Optional[List[ProdutoUtimix]] = None):
        if produtos is None:
            produtos = self.cache.get_todos()

        if not produtos:
            print("[AVISO] Nenhum produto para exportar.")
            return

        PASTA_PLANILHAS.mkdir(parents=True, exist_ok=True)
        data = datetime.now().strftime("%Y-%m-%d")
        hora = datetime.now().strftime("%H%M%S")
        arquivo = PASTA_PLANILHAS / f"fornecedor_utimix_{data}_{hora}.csv"

        # Ordem de colunas orientada ao usuário final
        campos = [
            "titulo", "quantidade", "preco",
            "peso", "comprimento", "largura", "altura", "dimensoes",
            "inmetro", "embalagem", "composicao", "tamanho", "cor", "contem",
            "url", "imagem", "codigo", "codigo_barras", "ncm", "ipi",
            "categoria", "fornecedor", "data_atualizacao",
        ]

        with open(arquivo, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=campos, delimiter=";", extrasaction="ignore")
            writer.writeheader()
            for p in produtos:
                writer.writerow(p.to_dict())

        print(f"\n[CSV] {len(produtos)} produtos -> {arquivo}")
        return arquivo

    # ------------------------------------------------------------------
    # Diagnóstico (modo --diagnostico)
    # ------------------------------------------------------------------

    async def diagnostico(self):
        """Mapeia estrutura do site sem coletar: mostra categorias e amostra de produtos."""
        print("=" * 70)
        print("DIAGNÓSTICO UTIMIX - Mapeamento de estrutura")
        print("=" * 70)

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=self.headless,
                args=["--disable-blink-features=AutomationControlled"]
            )
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            )
            page = await context.new_page()

            login_ok = await self.login(page)
            print(f"\n[LOGIN] {'OK' if login_ok else 'FALHOU (continuando sem login)'}")

            categorias = await self.explorar_categorias(page)

            # Amostra de 1 produto por categoria
            print("\n[AMOSTRA] Testando extração em 1 produto por categoria...")
            for cat in categorias[:5]:
                print(f"\n  -> {cat['nome']} ({cat['url']})")
                prods = await self.coletar_urls_categoria(page, cat, limite=1)
                for info in prods[:1]:
                    p_det = await self.extrair_detalhes(page, info)
                    print(f"    Título:  {p_det.titulo[:60]}")
                    print(f"    Código:  {p_det.codigo}")
                    print(f"    Preço:   {p_det.preco}")
                    print(f"    Imagem:  {p_det.imagem[:60] if p_det.imagem else '(sem imagem)'}")
                    print(f"    EAN:     {p_det.codigo_barras or '(não encontrado)'}")
                    print(f"    Medidas: {p_det.dimensoes or '(não encontradas)'}")
                    print(f"    Peso:    {p_det.peso or '(não encontrado)'}")

            await browser.close()

        print("\n[FIM] Diagnóstico concluído.")

    # ------------------------------------------------------------------
    # Coleta completa
    # ------------------------------------------------------------------

    async def coletar_todos(self, limite_por_categoria: Optional[int] = None):
        print("=" * 70)
        print("COLETOR UTIMIX v1 - Coleta Completa com Cache")
        print("=" * 70)
        print(f"[INFO] Iniciado em: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        if limite_por_categoria:
            print(f"[INFO] Limite por categoria: {limite_por_categoria}")

        inicio = time.perf_counter()

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=self.headless,
                args=["--disable-blink-features=AutomationControlled"]
            )
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            )
            page = await context.new_page()

            login_ok = await self.login(page)
            if not login_ok:
                print("[AVISO] Continuando sem login – preços podem ser restritos")

            categorias = await self.explorar_categorias(page)

            if not categorias:
                print("[ERRO] Nenhuma categoria encontrada. Execute --diagnostico para depurar.")
                await browser.close()
                return

            urls_globais: Set[str] = set()

            for i, cat in enumerate(categorias, 1):
                print(f"\n[CAT {i}/{len(categorias)}] {cat['nome']}")
                prods_info = await self.coletar_urls_categoria(page, cat, limite_por_categoria)
                # Remove duplicatas globais
                prods_info = [p for p in prods_info if p["url"] not in urls_globais]
                for p in prods_info:
                    urls_globais.add(p["url"])

                print(f"  -> {len(prods_info)} produtos unicos a extrair")

                for j, info in enumerate(prods_info, 1):
                    produto = await self.extrair_detalhes(page, info)

                    if not produto.titulo or not produto.codigo:
                        continue

                    if self.cache.eh_novo(produto):
                        self.novos += 1
                        self.cache.salvar(produto)
                        if self.novos <= 10 or self.novos % 50 == 0:
                            print(f"    [NOVO] {produto.codigo}: {produto.titulo[:50]} | {produto.preco}")
                    elif self.cache.preco_alterado(produto):
                        self.atualizados += 1
                        antigo = self.cache.get(produto.codigo)
                        print(f"    [ATUALIZADO] {produto.codigo}: {antigo.preco} -> {produto.preco}")
                        self.cache.salvar(produto)
                    else:
                        self.sem_alteracao += 1

                    self.produtos_coletados.append(produto)
                    await asyncio.sleep(0.3)

            await browser.close()

        duracao = time.perf_counter() - inicio
        velocidade = len(self.produtos_coletados) / (duracao / 60) if duracao > 0 else 0

        print("\n" + "=" * 70)
        print("[FIM] COLETA CONCLUÍDA")
        print("=" * 70)
        print(f"  Produtos processados: {len(self.produtos_coletados)}")
        print(f"  Novos:               {self.novos}")
        print(f"  Preços alterados:    {self.atualizados}")
        print(f"  Sem alteração:       {self.sem_alteracao}")
        print(f"  Total no cache:      {self.cache.count()}")
        print(f"  Duração:             {duracao:.1f}s ({velocidade:.1f} prod/min)")

        self.exportar_csv()
        self.cache.fechar()


# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Coletor Utimix v1")
    parser.add_argument("--limite", type=int, default=None, help="Limite de produtos por categoria")
    parser.add_argument("--diagnostico", action="store_true", help="Mapeia estrutura do site sem coletar")
    parser.add_argument("--exportar-cache", action="store_true", help="Gera CSV do cache existente sem coletar")
    parser.add_argument("--headless", action="store_true", default=True, help="Modo headless (padrão: ativo)")
    parser.add_argument("--visible", action="store_true", help="Abre janela do navegador (debug)")
    args = parser.parse_args()

    headless = not args.visible

    if args.exportar_cache:
        coletor = ColetorUtimix(headless=headless)
        coletor.exportar_csv()
        coletor.cache.fechar()
    elif args.diagnostico:
        coletor = ColetorUtimix(headless=headless)
        asyncio.run(coletor.diagnostico())
    else:
        coletor = ColetorUtimix(headless=headless)
        asyncio.run(coletor.coletar_todos(limite_por_categoria=args.limite))
