#!/usr/bin/env python3
"""
Coletor Emilar v1 - Baseado nos padrões Clink e Zeinimport
Extrai produtos do site Emilar (OpenCart) com cache incremental
"""
import asyncio
import csv
import sqlite3
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Set
from playwright.async_api import async_playwright, Page
import re

# Configurações
BASE_URL = "https://www.emilar.com.br"

# Categorias principais (categorias raiz do site)
CATEGORIAS = [
    # Categorias principais encontradas
    ("1", "1-EMILAR-IMPORT"),        # 501 produtos
    ("13", "UTILIDADES-DOMESTICO"),  # 232 produtos
    ("22", "LIMPEZA"),               # 108 produtos  
    ("42", "JOGO-BRINQUEIRO"),       # 17 produtos
    ("48", "FERRAMENTA"),            # 98 produtos
    ("51", "PERFUMARIA"),            # 49 produtos
    ("52", "ESCOVA-DENTAL"),         # 24 produtos
    ("53", "PENTE"),                 # 16 produtos
    ("54", "HIGIENE-PESSOAL"),       # 9 produtos
    ("55", "ARTIGO-DE-FESTA"),      # 93 produtos
    ("56", "GERAL"),                 # 93 produtos
    ("57", "ELETRICA"),              # 34 produtos
    ("60", "AUTO-MOTO-BIKE"),        # 6 produtos
    ("64", "PAPELARIA"),             # 86 produtos
    ("65", "ESCOLAR"),               # 26 produtos
    ("70", "RELOGIO"),               # 1 produtos
    ("71", "UTILIDADE-GERAL"),       # 77 produtos
    ("72", "EDUCATIVOS"),            # 2 produtos
    ("75", "JOGO-BRINQUEIRO-2"),     # 15 produtos
    ("76", "MAMADEIRA-BABY"),        # 22 produtos
    ("80", "PRESENTE"),              # 23 produtos
    ("85", "ESCRITORIO"),            # 32 produtos
    ("86", "CALCULADORA"),           # 1 produtos
    ("89", "PLACAS"),                # 27 produtos
    # Subcategorias tipo que você mencionou
    ("103", "UTILIDADES"),           # 96 produtos
    ("104", "GARRAFA-CANECA"),       # 49 produtos
    ("105", "BANHEIRO"),             # 26 produtos
    ("106", "ORGANIZADOR"),          # 18 produtos
    ("107", "CURTICULA"),            # 29 produtos
    ("108", "PETS"),                 # 96 produtos
    ("110", "SUPORTE-CELULAR"),      # 3 produtos
    ("111", "MEIAS"),                # 64 produtos
]

@dataclass
class ProdutoEmilar:
    url: str = ""
    titulo: str = ""
    codigo: str = ""  # SKU
    preco: str = ""
    preco_promocional: str = ""
    categoria: str = ""
    subcategoria: str = ""
    fornecedor: str = "Emilar"
    imagem: str = ""
    descricao: str = ""
    # Medidas individuais
    altura: str = ""
    largura: str = ""
    comprimento: str = ""
    dimensoes: str = ""  # Texto original completo
    peso: str = ""
    # Atributos extras
    composicao: str = ""
    tamanho: str = ""
    contem: str = ""
    cor: str = ""
    validade: str = ""
    referencia: str = ""
    codigo_barras: str = ""
    data_atualizacao: str = ""

class CacheEmilar:
    def __init__(self, db_path: str = "dados/cache/cache_emilar.db"):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS produtos (
                codigo TEXT PRIMARY KEY,
                url TEXT,
                titulo TEXT,
                preco TEXT,
                preco_promocional TEXT,
                categoria TEXT,
                subcategoria TEXT,
                imagem TEXT,
                descricao TEXT,
                dimensoes TEXT,
                altura TEXT,
                largura TEXT,
                comprimento TEXT,
                peso TEXT,
                composicao TEXT,
                tamanho TEXT,
                contem TEXT,
                cor TEXT,
                validade TEXT,
                referencia TEXT,
                codigo_barras TEXT,
                data_atualizacao TEXT
            )
        ''')
        conn.commit()
        conn.close()
    
    def get_produto(self, codigo: str) -> Optional[ProdutoEmilar]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM produtos WHERE codigo = ?", (codigo,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return ProdutoEmilar(
                url=row[1], titulo=row[2], codigo=row[0], preco=row[3],
                preco_promocional=row[4], categoria=row[5], subcategoria=row[6],
                imagem=row[7], descricao=row[8], dimensoes=row[9], 
                altura=row[10], largura=row[11], comprimento=row[12], peso=row[13],
                composicao=row[14], tamanho=row[15], contem=row[16], cor=row[17],
                validade=row[18], referencia=row[19], codigo_barras=row[20],
                data_atualizacao=row[21]
            )
        return None
    
    def salvar_produto(self, produto: ProdutoEmilar):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO produtos 
            (codigo, url, titulo, preco, preco_promocional, categoria, subcategoria, 
             imagem, descricao, dimensoes, altura, largura, comprimento, peso, 
             composicao, tamanho, contem, cor, validade, referencia, codigo_barras, data_atualizacao)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            produto.codigo, produto.url, produto.titulo, produto.preco,
            produto.preco_promocional, produto.categoria, produto.subcategoria,
            produto.imagem, produto.descricao, produto.dimensoes,
            produto.altura, produto.largura, produto.comprimento, produto.peso,
            produto.composicao, produto.tamanho, produto.contem, produto.cor,
            produto.validade, produto.referencia, produto.codigo_barras,
            datetime.now().isoformat()
        ))
        conn.commit()
        conn.close()
    
    def get_todos_produtos(self) -> List[ProdutoEmilar]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM produtos")
        rows = cursor.fetchall()
        conn.close()
        
        return [ProdutoEmilar(
            url=row[1], titulo=row[2], codigo=row[0], preco=row[3],
            preco_promocional=row[4], categoria=row[5], subcategoria=row[6],
            imagem=row[7], descricao=row[8], dimensoes=row[9], 
            altura=row[10], largura=row[11], comprimento=row[12], peso=row[13],
            composicao=row[14], tamanho=row[15], contem=row[16], cor=row[17],
            validade=row[18], referencia=row[19], codigo_barras=row[20],
            data_atualizacao=row[21]
        ) for row in rows]

class ColetorEmilar:
    def __init__(self):
        self.cache = CacheEmilar()
        self.produtos_coletados: List[ProdutoEmilar] = []
        self.novos_produtos = 0
        self.precos_alterados = 0
        self.email = "tonachina.marketplaces@gmail.com"
        self.senha = "Restrito#66"
    
    async def login(self, page: Page) -> bool:
        """Realiza login no site Emilar"""
        print("\n[LOGIN] Iniciando autenticação...")
        
        try:
            # Acessa página de login
            login_url = f"{BASE_URL}/index.php?route=account/login"
            await page.goto(login_url, wait_until="networkidle")
            await page.wait_for_timeout(2000)
            
            # Preenche campos
            await page.fill('input[name="email_login"]', self.email)
            await page.fill('input[name="password"]', self.senha)
            print("  [OK] Credenciais preenchidas")
            
            # Clica em login
            await page.click('button[type="submit"]')
            print("  [OK] Botão de login clicado")
            
            # Aguarda redirecionamento
            await page.wait_for_timeout(3000)
            
            # Verifica se login foi bem-sucedido
            url_atual = page.url
            if "account/login" not in url_atual:
                print("  [OK] Login realizado com sucesso!")
                return True
            else:
                # Verifica mensagem de erro
                erro = await page.query_selector('.alert-danger, .text-danger')
                if erro:
                    msg = await erro.inner_text()
                    print(f"  [ERRO] Erro no login: {msg}")
                else:
                    print("  [ERRO] Falha no login - verifique credenciais")
                return False
                
        except Exception as e:
            print(f"  [ERRO] Erro durante login: {e}")
            return False
    
    async def coletar_categoria(self, page: Page, categoria_path: str, categoria_nome: str, limite: Optional[int] = None) -> List[ProdutoEmilar]:
        """Coleta produtos de uma categoria com paginação"""
        produtos = []
        pagina = 1
        
        while True:
            if limite and len(produtos) >= limite:
                break
            
            # URL correta do Emilar (OpenCart)
            url = f"{BASE_URL}/index.php?route=product/category&path={categoria_path}"
            if pagina > 1:
                url += f"&page={pagina}"
            
            print(f"  [Página {pagina}] {categoria_nome}")
            
            try:
                await page.goto(url, wait_until="domcontentloaded")
                await page.wait_for_timeout(3000)
                
                # Extrai produtos da página
                produtos_pagina = await self.extrair_produtos_pagina(page, categoria_nome)
                
                if not produtos_pagina:
                    break
                
                produtos.extend(produtos_pagina)
                print(f"    → {len(produtos_pagina)} produtos (Total: {len(produtos)})")
                
                # Verifica se há próxima página - procura link de página atual + 1
                tem_proxima = await page.query_selector(f'.pagination a[href*="page={pagina + 1}"]')
                if not tem_proxima:
                    # Tenta outro seletor
                    links_paginas = await page.query_selector_all('.pagination a')
                    tem_proxima = False
                    for link in links_paginas:
                        texto = await link.inner_text()
                        if texto.strip() == str(pagina + 1):
                            tem_proxima = True
                            break
                
                if not tem_proxima:
                    break
                
                pagina += 1
                await asyncio.sleep(1)
                
            except Exception as e:
                print(f"    [ERRO] {e}")
                break
        
        return produtos[:limite] if limite else produtos
    
    async def extrair_produtos_pagina(self, page: Page, categoria: str) -> List[ProdutoEmilar]:
        """Extrai produtos da página atual usando seletores específicos do Emilar"""
        produtos = []
        
        # Espera produtos carregarem
        await page.wait_for_timeout(2000)
        
        # Seletores específicos do tema Emilar (OpenCart Vista)
        seletores_produto = [
            '.itembox',           # Container principal
            '.product-item',      # Alternativa
            '[class*="itembox"]', # Fallback
        ]
        
        elementos = []
        for seletor in seletores_produto:
            try:
                elementos = await page.query_selector_all(seletor)
                if elementos and len(elementos) > 0:
                    print(f"    [DEBUG] Encontrados {len(elementos)} elementos com '{seletor}'")
                    break
            except:
                continue
        
        if not elementos:
            print(f"    [AVISO] Nenhum produto encontrado na página")
            return produtos
        
        # Processa elementos encontrados
        for elem in elementos[:10]:  # Limita para teste
            try:
                produto = ProdutoEmilar()
                produto.categoria = categoria
                
                # Título - .itembox-title
                titulo_elem = await elem.query_selector('.itembox-title, h3, h4')
                if titulo_elem:
                    produto.titulo = await titulo_elem.inner_text()
                    produto.titulo = produto.titulo.strip()
                
                # URL e ID - .itembox-image-link ou .itembox-inner
                link_elem = await elem.query_selector('.itembox-image-link, .itembox-inner, a[href*="/"][title]')
                if link_elem:
                    href = await link_elem.get_attribute('href')
                    if href:
                        produto.url = href if href.startswith('http') else BASE_URL + '/' + href.lstrip('/')
                        # Extrai ID da URL: /{id}-{nome}
                        match = re.search(r'/([0-9]+)-', produto.url)
                        if match:
                            produto.codigo = match.group(1)
                
                # Código alternativo - .itembox-model (Cód.: XXXX)
                if not produto.codigo:
                    codigo_elem = await elem.query_selector('.itembox-model')
                    if codigo_elem:
                        codigo_texto = await codigo_elem.inner_text()
                        match = re.search(r'Cód\.?:\s*([A-Z0-9\-]+)', codigo_texto)
                        if match:
                            produto.codigo = match.group(1)
                
                # Preço - .itembox-price
                preco_elem = await elem.query_selector('.itembox-price, .price, [class*="price"]')
                if preco_elem:
                    preco_texto = await preco_elem.inner_text()
                    # Procura padrão R$ XX,XX
                    match = re.search(r'R?\$?\s*([\d.,]+)', preco_texto)
                    if match:
                        produto.preco = f"R$ {match.group(1)}"
                
                # Imagem - img com data-src
                img_elem = await elem.query_selector('img')
                if img_elem:
                    src = await img_elem.get_attribute('data-src') or await img_elem.get_attribute('src')
                    if src and not src.startswith('data:'):
                        produto.imagem = src if src.startswith('http') else BASE_URL + '/' + src.lstrip('/')
                
                # Validação
                if produto.titulo and produto.codigo:
                    produtos.append(produto)
                    print(f"      ✓ {produto.codigo}: {produto.titulo[:40]}... | {produto.preco}")
                    
            except Exception as e:
                continue
        
        return produtos
    
    async def extrair_detalhes_produto(self, page: Page, produto: ProdutoEmilar) -> ProdutoEmilar:
        """Extrai detalhes da página do produto usando Schema.org e HTML"""
        if not produto.url:
            return produto
        
        try:
            await page.goto(produto.url, wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            # Extrai JSON-LD (Schema.org)
            jsonld_data = await page.evaluate('''() => {
                const scripts = document.querySelectorAll('script[type="application/ld+json"]');
                for (const script of scripts) {
                    try {
                        const data = JSON.parse(script.textContent);
                        if (data['@type'] === 'Product') {
                            return data;
                        }
                    } catch (e) {}
                }
                return null;
            }''')
            
            if jsonld_data:
                print(f"    [Schema.org] Dados encontrados")
                
                # Preço do Schema.org
                if jsonld_data.get('offers') and jsonld_data['offers'].get('price'):
                    preco = jsonld_data['offers']['price']
                    produto.preco = f"R$ {preco}"
                    print(f"      → Preço: {produto.preco}")
                
                # Descrição
                if jsonld_data.get('description'):
                    descricao = jsonld_data['description']
                    # Limpa e formata
                    descricao = descricao.replace('\\u00e7', 'ç').replace('\\u00e3', 'ã').replace('\\u00e1', 'á')
                    descricao = descricao.replace('\\u00e9', 'é').replace('\\u00ed', 'í').replace('\\u00f3', 'ó')
                    descricao = descricao.replace('\\u00fa', 'ú').replace('\\u00f5', 'õ').replace('\\u00e2', 'â')
                    descricao = descricao.replace('\\u00ea', 'ê').replace('\\u00f4', 'ô').replace('\\u00e0', 'à')
                    descricao = descricao.replace('\\u00f5', 'õ').replace('\\u00fc', 'ü')
                    produto.descricao = descricao[:500]
                    print(f"      → Descrição: {descricao[:80]}...")
                    
                    # Parseia atributos da descrição
                    self.parsear_atributos_descricao(produto, descricao)
                
                # Tenta extrair medidas do título também
                self.extrair_medidas_do_titulo(produto)
                
                # SKU do Schema
                if jsonld_data.get('productID'):
                    produto.codigo = str(jsonld_data['productID'])
                
                # Imagem do Schema
                if jsonld_data.get('image') and len(jsonld_data['image']) > 0:
                    img_url = jsonld_data['image'][0] if isinstance(jsonld_data['image'], list) else jsonld_data['image']
                    produto.imagem = img_url.replace('\\/', '/')
            
            # Extrai dados do HTML (backup)
            html = await page.content()
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # Procura lista de informações
            info_div = soup.find(string=lambda text: text and 'Informações do Produto' in text)
            if info_div:
                parent = info_div.find_parent(['div', 'p', 'section'])
                if parent:
                    lista = parent.find_next('ul') or parent.find('ul')
                    if lista:
                        for li in lista.find_all('li'):
                            texto = li.text.strip()
                            print(f"      → {texto[:60]}")
                            
                            if 'SKU:' in texto:
                                match = re.search(r'SKU:\s*(.+)', texto)
                                if match:
                                    produto.codigo = match.group(1).strip()
                            elif 'Dimensões:' in texto:
                                match = re.search(r'Dimensões:\s*(.+)', texto)
                                if match:
                                    produto.dimensoes = match.group(1).strip()
                            elif 'Peso:' in texto:
                                match = re.search(r'Peso:\s*(.+)', texto)
                                if match:
                                    produto.peso = match.group(1).strip()
            
            # Busca preço no HTML se não encontrou no Schema
            if not produto.preco:
                preco_elem = await page.query_selector('[class*="price"], .regular-price, .product-price')
                if preco_elem:
                    preco_texto = await preco_elem.inner_text()
                    match = re.search(r'R?\$?\s*([\d.,]+)', preco_texto)
                    if match:
                        produto.preco = f"R$ {match.group(1)}"
            
        except Exception as e:
            print(f"    [ERRO detalhes] {produto.codigo}: {e}")
        
        return produto
    
    def parsear_atributos_descricao(self, produto: ProdutoEmilar, descricao: str):
        """Parseia atributos específicos da descrição"""
        atributos = {
            'composicao': r'COMPOSI[ÇC][ÃA]O:\s*([^\n]+)',
            'tamanho': r'TAMANHO\s*APROX\.?:\s*([^\n]+)',
            'contem': r'CONT[ÉE]M:\s*([^\n]+)',
            'cor': r'COR:\s*([^\n]+)',
            'validade': r'VALIDADE:\s*([^\n]+)',
            'referencia': r'REFER[ÊE]NCIA:\s*([^\n]+)',
            'codigo_barras': r'C[ÓO]DIGO\s*DE\s*BARRAS:\s*([^\n]+)',
        }
        
        for campo, padrao in atributos.items():
            match = re.search(padrao, descricao, re.IGNORECASE)
            if match:
                valor = match.group(1).strip()
                print(f"      → {campo.upper()}: {valor[:50]}")
                # Preenche diretamente no produto
                setattr(produto, campo, valor)
        
        # Extrai medidas (altura x largura x comprimento)
        self.extrair_medidas(produto, descricao)
        
        # Extrai peso
        self.extrair_peso(produto, descricao)
    
    def extrair_medidas(self, produto: ProdutoEmilar, texto: str):
        """Extrai altura x largura x comprimento do texto"""
        # Padrões comuns: 
        # "6 cm x 15 cm x 3 cm" 
        # "65CM X 46CM" 
        # "12X14CM"
        # "14,5 CM X LARG. 10 CM"
        # "COMP. 14,5 CM X LARG. 10 CM"
        
        padroes = [
            # Formato: Altura x Largura x Comprimento (3 dimensões)
            r'(\d+[,.]?\d*)\s*(cm|CM|mm|MM|m|M)[\sxX×]+(\d+[,.]?\d*)\s*(cm|CM|mm|MM|m|M)[\sxX×]+(\d+[,.]?\d*)\s*(cm|CM|mm|MM|m|M)',
            # Formato: Comprimento x Largura (2 dimensões)
            r'(\d+[,.]?\d*)\s*(cm|CM|mm|MM|m|M)[\sxX×]+(\d+[,.]?\d*)\s*(cm|CM|mm|MM|m|M)',
            # Formato com texto: "COMP. 14,5 CM X LARG. 10 CM"
            r'COMP\.?\s*(\d+[,.]?\d*)\s*(cm|CM|mm|MM|m|M)[\sxX]+(?:LARG\.?|ALT\.?)?\s*(\d+[,.]?\d*)\s*(cm|CM|mm|MM|m|M)',
            # Formato de dimensões explícito
            r'Dimens[õo]es:\s*(\d+[,.]?\d*)\s*(cm|CM|mm|MM|m|M)[\sxX]+(\d+[,.]?\d*)\s*(cm|CM|mm|MM|m|M)(?:[\sxX]+(\d+[,.]?\d*)\s*(cm|CM|mm|MM|m|M))?',
        ]
        
        for padrao in padroes:
            match = re.search(padrao, texto, re.IGNORECASE)
            if match:
                grupos = match.groups()
                if len(grupos) >= 6 and grupos[4]:  # 3 dimensões
                    # Assume: altura x largura x comprimento ou similar
                    medida1 = f"{grupos[0]} {grupos[1]}"
                    medida2 = f"{grupos[2]} {grupos[3]}"
                    medida3 = f"{grupos[4]} {grupos[5]}"
                    
                    # Tenta identificar qual é qual baseado no contexto
                    # Se tiver "COMP." no texto antes, provavelmente é comprimento
                    if 'COMP' in texto[:match.start()].upper() or 'COMPRIMENTO' in texto[:match.start()].upper():
                        produto.comprimento = medida1
                        produto.largura = medida2
                        produto.altura = medida3
                    else:
                        # Ordem padrão: altura x largura x comprimento
                        produto.altura = medida1
                        produto.largura = medida2
                        produto.comprimento = medida3
                    
                    produto.dimensoes = f"{medida1} x {medida2} x {medida3}"
                    print(f"      → MEDIDAS: {produto.altura} x {produto.largura} x {produto.comprimento}")
                    
                elif len(grupos) >= 4:  # 2 dimensões
                    medida1 = f"{grupos[0]} {grupos[1]}"
                    medida2 = f"{grupos[2]} {grupos[3]}"
                    
                    produto.comprimento = medida1
                    produto.largura = medida2
                    produto.dimensoes = f"{medida1} x {medida2}"
                    print(f"      → MEDIDAS: {produto.comprimento} x {produto.largura}")
                
                return  # Sai após encontrar o primeiro padrão
    
    def extrair_peso(self, produto: ProdutoEmilar, texto: str):
        """Extrai peso do texto"""
        padroes = [
            r'Peso:\s*(\d+[,.]?\d*)\s*(kg|KG|g|G|gr|GR)',
            r'PESO:\s*(\d+[,.]?\d*)\s*(kg|KG|g|G|gr|GR)',
            r'(\d+[,.]?\d*)\s*(kg|KG|g|G|gr|GR)\s*(?:de\s*)?peso',
            r'peso\s*(?:aprox\.?)?[:\s]*(\d+[,.]?\d*)\s*(kg|KG|g|G|gr|GR)',
        ]
        
        for padrao in padroes:
            match = re.search(padrao, texto, re.IGNORECASE)
            if match:
                peso_valor = match.group(1).replace(',', '.')
                peso_unidade = match.group(2).upper()
                produto.peso = f"{peso_valor} {peso_unidade}"
                print(f"      → PESO: {produto.peso}")
                return
    
    def extrair_medidas_do_titulo(self, produto: ProdutoEmilar):
        """Tenta extrair medidas do título do produto"""
        if produto.titulo:
            # Padrões comuns no título: "65CM X 46CM", "12/07001", "60MM"
            padroes = [
                r'(\d+[,.]?\d*)\s*(cm|CM|mm|MM)[\sxX×]+(\d+[,.]?\d*)\s*(cm|CM|mm|MM)',
                r'(\d+[,.]?\d*)\s*(cm|CM|mm|MM)[\sxX×]+(\d+[,.]?\d*)\s*(cm|CM|mm|MM)[\sxX×]+(\d+[,.]?\d*)\s*(cm|CM|mm|MM)',
            ]
            
            for padrao in padroes:
                match = re.search(padrao, produto.titulo)
                if match:
                    grupos = match.groups()
                    if len(grupos) >= 6:  # 3 dimensões
                        produto.altura = f"{grupos[0]} {grupos[1]}"
                        produto.largura = f"{grupos[2]} {grupos[3]}"
                        produto.comprimento = f"{grupos[4]} {grupos[5]}"
                        produto.dimensoes = f"{produto.altura} x {produto.largura} x {produto.comprimento}"
                    elif len(grupos) >= 4:  # 2 dimensões
                        produto.comprimento = f"{grupos[0]} {grupos[1]}"
                        produto.largura = f"{grupos[2]} {grupos[3]}"
                        produto.dimensoes = f"{produto.comprimento} x {produto.largura}"
                    print(f"      → MEDIDAS (do título): {produto.dimensoes}")
                    return
    
    async def coletar_todos(self, limite_por_categoria: Optional[int] = None):
        """Coleta de todas as categorias"""
        print("=" * 70)
        print("COLETOR EMILAR v1 - Coleta com Cache")
        print("=" * 70)
        print(f"[INFO] Iniciado em: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        inicio = time.perf_counter()
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={"width": 1920, "height": 1080})
            page = await context.new_page()
            
            # Realiza login
            login_ok = await self.login(page)
            if not login_ok:
                print("[AVISO] Continuando sem login - preços podem ser diferentes")
            
            # Coleta de todas as categorias principais
            for cat_path, cat_nome in CATEGORIAS:
                print(f"\n[CATEGORIA] {cat_nome}")
                produtos_cat = await self.coletar_categoria(page, cat_path, cat_nome, limite_por_categoria)
                
                # Extrai detalhes de cada produto
                print(f"\n  [DETALHES] Extraindo informações de {len(produtos_cat)} produtos...")
                for i, produto in enumerate(produtos_cat):
                    print(f"    [{i+1}/{len(produtos_cat)}] {produto.titulo[:40]}...")
                    await self.extrair_detalhes_produto(page, produto)
                    await asyncio.sleep(0.5)
                
                self.produtos_coletados.extend(produtos_cat)
            
            await browser.close()
        
        # Processa produtos e atualiza cache
        print(f"\n[FASE 2] Processando {len(self.produtos_coletados)} produtos...")
        
        for produto in self.produtos_coletados:
            existente = self.cache.get_produto(produto.codigo)
            
            if not existente:
                self.novos_produtos += 1
                self.cache.salvar_produto(produto)
                print(f"  [NOVO] {produto.codigo}: {produto.titulo[:50]}...")
            elif existente.preco != produto.preco:
                self.precos_alterados += 1
                self.cache.salvar_produto(produto)
                print(f"  [ATUALIZADO] {produto.codigo}: {existente.preco} -> {produto.preco}")
        
        # Exporta CSV
        self.exportar_csv()
        
        duracao = time.perf_counter() - inicio
        velocidade = len(self.produtos_coletados) / (duracao / 60) if duracao > 0 else 0
        
        print("\n" + "=" * 70)
        print("[FIM] COLETA CONCLUÍDA")
        print("=" * 70)
        print(f"  Produtos coletados: {len(self.produtos_coletados)}")
        print(f"  Novos produtos: {self.novos_produtos}")
        print(f"  Preços alterados: {self.precos_alterados}")
        print(f"  Duração: {duracao:.1f}s ({velocidade:.1f} prod/min)")
    
    def exportar_csv(self):
        """Exporta para CSV com todos os campos"""
        data_atual = datetime.now().strftime('%Y-%m-%d')
        hora_atual = datetime.now().strftime('%H%M%S')
        pasta_planilhas = Path('dados/planilhas/emilar')
        pasta_planilhas.mkdir(parents=True, exist_ok=True)
        
        arquivo = pasta_planilhas / f'fornecedor_emilar_{data_atual}_{hora_atual}.csv'
        
        produtos = self.cache.get_todos_produtos()
        
        with open(arquivo, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f, delimiter=';', quoting=csv.QUOTE_MINIMAL)
            # Cabeçalho com todos os campos incluindo medidas individuais
            writer.writerow([
                'url', 'titulo', 'codigo', 'preco', 'preco_promocional', 
                'categoria', 'subcategoria', 'fornecedor', 'imagem', 
                'altura', 'largura', 'comprimento', 'dimensoes', 'peso', 'descricao',
                'composicao', 'tamanho', 'contem', 'cor', 'validade', 
                'referencia', 'codigo_barras'
            ])
            
            for p in produtos:
                writer.writerow([
                    p.url, p.titulo, p.codigo, p.preco, p.preco_promocional,
                    p.categoria, p.subcategoria, p.fornecedor, p.imagem,
                    p.altura, p.largura, p.comprimento, p.dimensoes, p.peso, p.descricao,
                    p.composicao, p.tamanho, p.contem, p.cor, p.validade,
                    p.referencia, p.codigo_barras
                ])
        
        print(f"\n[CSV] {len(produtos)} produtos -> {arquivo}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Coletor Emilar')
    parser.add_argument('--limite', type=int, help='Limite por categoria')
    parser.add_argument('--headless', action='store_true', help='Modo headless')
    
    args = parser.parse_args()
    
    coletor = ColetorEmilar()
    asyncio.run(coletor.coletar_todos(args.limite))
