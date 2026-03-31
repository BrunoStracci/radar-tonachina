#!/usr/bin/env python3
"""
Coletor Zeinimport v11 - Coleta completa com cache e agendamento
Funcionalidades:
- Coleta todos os produtos do site (sem limite)
- Sistema de cache SQLite para comparacao de precos
- Atualiza apenas quando ha mudanca de preco ou novo produto
- Agendamento diario as 04:00 AM
"""

import asyncio
import csv
import re
import sys
import time
import sqlite3
import schedule
from pathlib import Path
from typing import List, Dict, Set, Optional
from dataclasses import dataclass, asdict
from datetime import datetime

from playwright.async_api import async_playwright, Page

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from modulo01_configuracoes.senhas_e_acessos import Senhas

URL_BASE = "https://b2b.zeinimport.com.br"
URL_LOGIN = f"{URL_BASE}/entrar"
PASTA_PLANILHAS = ROOT_DIR / "dados" / "planilhas"
# Cache em pasta local fora do OneDrive para evitar erros de I/O
PASTA_CACHE = Path("C:/temp/zeinimport_cache")
ARQUIVO_CACHE = PASTA_CACHE / "cache_zeinimport.db"

@dataclass
class ProdutoZeinimport:
    url: str = ""
    titulo: str = ""
    codigo: str = ""
    ncm: str = ""
    codigo_barras: str = ""
    embalagem: str = ""
    caixa_com: str = ""
    ipi: str = ""
    valor: str = ""
    categoria: str = ""
    subcategoria: str = ""
    fornecedor: str = "Zeinimport"
    imagem: str = ""
    inmetro: str = ""
    
    def to_dict(self) -> dict:
        return asdict(self)

class CacheManager:
    """Gerencia cache SQLite para comparacao de produtos"""
    
    def __init__(self):
        PASTA_CACHE.mkdir(exist_ok=True)
        self.conn = sqlite3.connect(str(ARQUIVO_CACHE))
        self._criar_tabela()
    
    def _criar_tabela(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS produtos (
                codigo TEXT PRIMARY KEY,
                url TEXT,
                titulo TEXT,
                ncm TEXT,
                codigo_barras TEXT,
                embalagem TEXT,
                caixa_com TEXT,
                ipi TEXT,
                valor TEXT,
                categoria TEXT,
                subcategoria TEXT,
                fornecedor TEXT,
                inmetro TEXT,
                data_atualizacao TEXT,
                preco_alterado INTEGER DEFAULT 0
            )
        ''')
        self.conn.commit()
    
    def obter_produto(self, codigo: str) -> Optional[Dict]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM produtos WHERE codigo = ?", (codigo,))
        row = cursor.fetchone()
        if row:
            colunas = [desc[0] for desc in cursor.description]
            return dict(zip(colunas, row))
        return None
    
    def salvar_produto(self, produto: ProdutoZeinimport, preco_alterado: bool = False):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO produtos 
            (codigo, url, titulo, ncm, codigo_barras, embalagem, caixa_com, ipi, 
             valor, categoria, subcategoria, fornecedor, inmetro, data_atualizacao, preco_alterado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            produto.codigo, produto.url, produto.titulo, produto.ncm, 
            produto.codigo_barras, produto.embalagem, produto.caixa_com, produto.ipi,
            produto.valor, produto.categoria, produto.subcategoria, produto.fornecedor,
            produto.inmetro, datetime.now().isoformat(), 1 if preco_alterado else 0
        ))
        self.conn.commit()
    
    def comparar_precos(self, produto: ProdutoZeinimport) -> tuple[bool, bool]:
        """Retorna (eh_novo, preco_alterado)"""
        existente = self.obter_produto(produto.codigo)
        if not existente:
            return True, False
        
        preco_alterado = existente.get('valor') != produto.valor
        return False, preco_alterado
    
    def obter_todos_produtos(self) -> List[Dict]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM produtos ORDER BY codigo")
        colunas = [desc[0] for desc in cursor.description]
        return [dict(zip(colunas, row)) for row in cursor.fetchall()]
    
    def fechar(self):
        self.conn.close()

class ColetorZeinimportV11:
    def __init__(self):
        self.produtos: List[ProdutoZeinimport] = []
        self.urls_produtos: List[Dict] = []
        self.cache = CacheManager()
        self.produtos_novos = 0
        self.produtos_atualizados = 0
        self.produtos_sem_alteracao = 0
    
    async def login(self, page: Page):
        print("[LOGIN] Efetuando login...")
        await page.goto(URL_LOGIN, wait_until="domcontentloaded", timeout=20000)
        await page.fill('input[type="email"]', Senhas.ZEIN_USER)
        await page.fill('input[type="password"]', Senhas.ZEIN_PASS)
        await page.click('button:has-text("Entrar")')
        await page.wait_for_timeout(4000)
        try:
            await page.click('button:has-text("Entendi")', timeout=2000)
            await page.wait_for_timeout(500)
        except:
            pass
        print("[LOGIN] OK")
    
    def _obter_subcategorias(self) -> List[str]:
        """Lista completa de TODAS as subcategorias REAIS do site"""
        categorias_base = [
            # BRINQUEDOS (51 subcategorias)
            "brinquedos/acessorios-boneca", "brinquedos/animais", "brinquedos/arco-e-flecha",
            "brinquedos/armas-dardo", "brinquedos/armas-gel", "brinquedos/armas-multifuncao",
            "brinquedos/aviao", "brinquedos/barracas-e-piscinas", "brinquedos/bate-volta",
            "brinquedos/bichinho-de-apertar", "brinquedos/binoculos", "brinquedos/bola",
            "brinquedos/bolha-de-sabao", "brinquedos/bonecas", "brinquedos/bonecos",
            "brinquedos/carro", "brinquedos/chocalhos", "brinquedos/controle-remoto",
            "brinquedos/crec-crec", "brinquedos/didatico", "brinquedos/dinossauro",
            "brinquedos/drone-sensor", "brinquedos/educativos", "brinquedos/espada",
            "brinquedos/esportivo", "brinquedos/estalos", "brinquedos/faz-de-conta",
            "brinquedos/game", "brinquedos/interativo", "brinquedos/jogos",
            "brinquedos/lanca-agua", "brinquedos/lanca-bolinhas", "brinquedos/lanca-discos",
            "brinquedos/lancador", "brinquedos/lousa", "brinquedos/micangas",
            "brinquedos/musical", "brinquedos/pega-peixe", "brinquedos/pelucia",
            "brinquedos/piao", "brinquedos/pistas", "brinquedos/primeira-idade",
            "brinquedos/profissoes", "brinquedos/robo", "brinquedos/skate-e-patins",
            "brinquedos/slime-e-massinhas", "brinquedos/trem", "brinquedos/triciclo",
            "brinquedos/varinha", "brinquedos/veiculo-lancador", "brinquedos/veiculos",
            # FERRAMENTAS (20 subcategorias)
            "ferramentas/abracadeira", "ferramentas/alicate", "ferramentas/antena",
            "ferramentas/bicicleta", "ferramentas/bomba", "ferramentas/cadeado",
            "ferramentas/carro", "ferramentas/chave-kit", "ferramentas/chave-teste",
            "ferramentas/cola", "ferramentas/estilete", "ferramentas/extensor",
            "ferramentas/jardim", "ferramentas/lanterna", "ferramentas/materiais-eletricos",
            "ferramentas/outros", "ferramentas/pintura", "ferramentas/protetor",
            "ferramentas/tesoura", "ferramentas/trena",
            # PET (4 subcategorias)
            "pet/coleira", "pet/comedouro", "pet/mordedor", "pet/outros",
            # VARIEDADES (43 subcategorias)
            "variedades/abajur", "variedades/abracadeiras", "variedades/almofadas",
            "variedades/artigos-esportes", "variedades/artigos-viagem", "variedades/bebe",
            "variedades/beleza", "variedades/bolsa", "variedades/bolsa-de-agua",
            "variedades/cadeira-camping", "variedades/campainha", "variedades/chaveiro",
            "variedades/controle", "variedades/costura", "variedades/decoracao",
            "variedades/escritorio", "variedades/espelho", "variedades/esporte",
            "variedades/essencia", "variedades/estante", "variedades/etiqueta",
            "variedades/expositor", "variedades/fita", "variedades/ginastica",
            "variedades/higiene", "variedades/ima", "variedades/luminaria",
            "variedades/massageador", "variedades/organizador", "variedades/outros",
            "variedades/porta-joia", "variedades/presente", "variedades/protecao",
            "variedades/puff", "variedades/relogio-mesa", "variedades/relogio-parede",
            "variedades/relogios", "variedades/som", "variedades/suporte",
            "variedades/vaso", "variedades/vaso-ceramica", "variedades/vela", "variedades/velas",
        ]
        return [f"{URL_BASE}/{cat}" for cat in categorias_base]
    
    async def coletar_urls_produtos(self, page: Page, limite: Optional[int] = None) -> List[Dict]:
        """Coleta URLs de produtos de todas as subcategorias com paginacao"""
        print(f"\n[FASE 1] Coletando URLs de produtos...")
        if limite:
            print(f"         Limite: {limite} produtos")
        else:
            print(f"         Modo: COLETA COMPLETA (todas as paginas)")
        
        subcategorias = self._obter_subcategorias()
        urls_coletadas: Set[str] = set()
        produtos_info: List[Dict] = []
        
        for url_sub in subcategorias:
            if limite and len(produtos_info) >= limite:
                break
            
            subcategoria_nome = url_sub.split('/')[-1]
            print(f"\n  [SUB] {subcategoria_nome}")
            
            pagina = 1
            produtos_subcategoria = 0
            
            while True:
                if limite and len(produtos_info) >= limite:
                    break
                
                # Constroi URL com paginacao
                url_pagina = f"{url_sub}?page={pagina}" if pagina > 1 else url_sub
                
                try:
                    await page.goto(url_pagina, wait_until="domcontentloaded", timeout=20000)
                    await page.wait_for_timeout(3000)
                    
                    # Fecha popup de cookies se aparecer
                    try:
                        await page.click('button:has-text("Entendi")', timeout=1500)
                    except:
                        pass
                    
                    html = await page.content()
                    padrao = r'data-codigo-produto=["\'](\d+)["\'][^>]*>.*?href=["\'](https://b2b\.zeinimport\.com\.br/[^"\']+)["\']'
                    matches = re.findall(padrao, html, re.DOTALL)
                    
                    # Se nao encontrou produtos nesta pagina, para a paginacao
                    if not matches:
                        break
                    
                    novos_produtos_pagina = 0
                    for codigo, url in matches:
                        if url not in urls_coletadas:
                            if limite and len(produtos_info) >= limite:
                                break
                            urls_coletadas.add(url)
                            produtos_info.append({
                                'codigo': codigo,
                                'url': url,
                                'subcategoria': subcategoria_nome
                            })
                            novos_produtos_pagina += 1
                    
                    produtos_subcategoria += novos_produtos_pagina
                    
                    # Se nao adicionou nenhum produto novo (todos duplicados), para
                    if novos_produtos_pagina == 0:
                        break
                    
                    pagina += 1
                    
                    # Limite de seguranca: maximo 50 paginas por subcategoria
                    if pagina > 50:
                        print(f"      [AVISO] Limite de 50 paginas atingido para {subcategoria_nome}")
                        break
                    
                except Exception as e:
                    print(f"      [ERRO pagina {pagina}] {e}")
                    break
            
            print(f"      +{produtos_subcategoria} produtos ({pagina-1} paginas) | Total geral: {len(produtos_info)}")
        
        print(f"\n[FASE 1] {len(produtos_info)} URLs coletadas de {len(subcategorias)} subcategorias")
        return produtos_info
    
    async def extrair_detalhes_produto(self, page: Page, prod_info: Dict) -> ProdutoZeinimport:
        url = prod_info['url']
        codigo = prod_info['codigo']
        subcategoria = prod_info.get('subcategoria', '')
        
        produto = ProdutoZeinimport(
            url=url,
            codigo=codigo,
            subcategoria=subcategoria,
            categoria='brinquedos'
        )
        
        tentativas = 0
        max_tentativas = 3
        
        while tentativas < max_tentativas:
            try:
                # Aguarda até que a página esteja completamente carregada (networkidle)
                await page.goto(url, wait_until="networkidle", timeout=30000)
                
                # Aguarda elementos principais aparecerem
                try:
                    await page.wait_for_selector('h1, .product-title, .titulo-produto', timeout=10000)
                except:
                    pass  # Continua mesmo se não encontrar o seletor específico
                
                # Aguarda mais tempo para JavaScript renderizar conteúdo dinâmico
                await page.wait_for_timeout(3000)
                
                # Fecha popup de cookies se aparecer
                try:
                    await page.click('button:has-text("Entendi")', timeout=2000)
                    await page.wait_for_timeout(500)
                except:
                    pass
                
                # Extrai título - tenta múltiplos seletores
                titulo = ""
                seletores_titulo = [
                    'h1',
                    '.product-title',
                    '.titulo-produto',
                    '[data-testid="product-title"]',
                    '.product-name',
                    'title'
                ]
                for seletor in seletores_titulo:
                    try:
                        elemento = await page.query_selector(seletor)
                        if elemento:
                            titulo = await elemento.inner_text()
                            if titulo and titulo.strip():
                                titulo = titulo.strip()
                                break
                    except:
                        continue
                
                if not titulo:
                    titulo = await page.title()
                
                produto.titulo = titulo.replace(' - Zeinimport', '').replace(' – Zeinimport', '').strip()
                
                # Extrai todo o texto da página para análise
                texto = await page.inner_text('body')
                
                # Extrai NCM
                try:
                    ncm_element = await page.query_selector(r'text=/NCM[\s:]*/i')
                    if ncm_element:
                        ncm_texto = await ncm_element.inner_text()
                        match = re.search(r'(\d{8}|\d{2}\.\d{2}\.\d{2}\.\d{2})', ncm_texto)
                        if match:
                            produto.ncm = match.group(1).replace('.', '')
                    if not produto.ncm:
                        match = re.search(r'NCM[\s:]*(\d[\d.]+)', texto, re.IGNORECASE)
                        if match:
                            produto.ncm = match.group(1).replace('.', '')
                except:
                    pass
                
                # Extrai EAN/Código de Barras
                try:
                    ean_element = await page.query_selector(r'text=/(?:EAN|GTIN|Código de Barras)[\s:]*/i')
                    if ean_element:
                        ean_texto = await ean_element.inner_text()
                        match = re.search(r'(\d{13}|\d{12}|\d{8})', ean_texto)
                        if match:
                            produto.codigo_barras = match.group(1)
                    if not produto.codigo_barras:
                        match = re.search(r'(?:EAN|GTIN)[\s:]*(\d+)', texto, re.IGNORECASE)
                        if match:
                            produto.codigo_barras = match.group(1)
                        else:
                            # Tenta no HTML
                            html = await page.content()
                            match = re.search(r'data-id-produid=["\'](\d{13})["\']', html)
                            if match:
                                produto.codigo_barras = match.group(1)
                except:
                    pass
                
                # Extrai Embalagem
                try:
                    emb_element = await page.query_selector(r'text=/Embalagem[\s:]*/i')
                    if emb_element:
                        emb_texto = await emb_element.inner_text()
                        match = re.search(r'Embalagem[\s:]*([^\n]+)', emb_texto, re.IGNORECASE)
                        if match:
                            produto.embalagem = match.group(1).strip()
                    if not produto.embalagem:
                        match = re.search(r'Embalagem[\s:]*([^\n]+)', texto, re.IGNORECASE)
                        if match:
                            produto.embalagem = match.group(1).strip()
                except:
                    pass
                
                # Extrai Caixa Com
                try:
                    match = re.search(r'Caixa Com[\s:]*([^\n]+)', texto, re.IGNORECASE)
                    if match:
                        produto.caixa_com = match.group(1).strip()
                except:
                    pass
                
                # Extrai IPI
                try:
                    match = re.search(r'IPI[\s:]*([\d,.]+)\s*%?', texto, re.IGNORECASE)
                    if match:
                        produto.ipi = match.group(1).strip() + '%'
                except:
                    pass
                
                # Extrai INMETRO
                try:
                    match = re.search(r'INMETRO[\s:]*([^\n]+)', texto, re.IGNORECASE)
                    if match:
                        produto.inmetro = match.group(1).strip()
                except:
                    pass
                
                # Extrai preço usando seletores específicos primeiro
                preco_encontrado = False
                seletores_preco = [
                    '.price',
                    '.product-price',
                    '.preco',
                    '.valor',
                    '[data-testid="product-price"]',
                    '.current-price',
                    '.price-current'
                ]
                
                for seletor in seletores_preco:
                    try:
                        elemento = await page.query_selector(seletor)
                        if elemento:
                            texto_preco = await elemento.inner_text()
                            match = re.search(r'R?\$?\s*([\d.,]+)', texto_preco)
                            if match:
                                produto.valor = f"R$ {match.group(1)}"
                                preco_encontrado = True
                                break
                    except:
                        continue
                
                # Se não achou por seletor, usa regex no HTML
                if not preco_encontrado:
                    html = await page.content()
                    precos_html = re.findall(r'class=["\'][^"\']*(?:price|preco|valor)[^"\']*["\'][^>]*>\s*R\$\s*([\d.,]+)', html, re.IGNORECASE)
                    
                    if precos_html:
                        produto.valor = f"R$ {precos_html[0]}"
                    else:
                        precos = re.findall(r'R\$\s*([\d.,]+)', texto)
                        if precos:
                            def parse_valor(v):
                                try:
                                    return float(v.replace('.', '').replace(',', '.'))
                                except:
                                    return 0.0
                            precos_filtrados = [p for p in precos if parse_valor(p) < 500]
                            if precos_filtrados:
                                produto.valor = f"R$ {min(precos_filtrados, key=parse_valor)}"
                            else:
                                produto.valor = f"R$ {precos[0]}"
                
                # Constroi URL da imagem baseada no código do produto
                # Padrao: https://zeinimports.agilecdn.com.br/{codigo}_thumb_1.jpg
                if produto.codigo:
                    produto.imagem = f"https://zeinimports.agilecdn.com.br/{produto.codigo}_thumb_1.jpg"
                
                # Verifica se dados essenciais foram extraídos
                if produto.titulo and produto.titulo != url:
                    break  # Sucesso, sai do loop de tentativas
                
                tentativas += 1
                if tentativas < max_tentativas:
                    print(f"    [TENTATIVA {tentativas}] Dados incompletos para {codigo}, tentando novamente...")
                    await page.wait_for_timeout(2000)  # Espera mais antes de tentar novamente
                
            except Exception as e:
                tentativas += 1
                if tentativas >= max_tentativas:
                    print(f"    [ERRO] Falha ao extrair {codigo}: {str(e)[:100]}")
                else:
                    await page.wait_for_timeout(2000)
        
        return produto
    
    async def coletar(self, limite: Optional[int] = None):
        print("=" * 70)
        print("COLETOR ZEINIMPORT v11 - Coleta Completa com Cache")
        print("=" * 70)
        print(f"[INFO] Iniciado em: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        inicio = time.perf_counter()
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={"width": 1920, "height": 1080})
            page = await context.new_page()
            
            await self.login(page)
            
            produtos_info = await self.coletar_urls_produtos(page, limite)
            
            print(f"\n[FASE 2] Extraindo detalhes de {len(produtos_info)} produtos...")
            workers_qtd = min(2, len(produtos_info))
            print(f"         Workers: {workers_qtd}")
            
            fila_produtos: asyncio.Queue = asyncio.Queue()
            for info in produtos_info:
                fila_produtos.put_nowait(info)
            
            resultado_lock = asyncio.Lock()
            indice_lock = asyncio.Lock()
            proximo_indice = 0
            
            async def obter_indice() -> int:
                nonlocal proximo_indice
                async with indice_lock:
                    proximo_indice += 1
                    return proximo_indice
            
            async def processar_produto(worker_id: int, worker_page: Page) -> None:
                while True:
                    try:
                        prod_info = fila_produtos.get_nowait()
                    except asyncio.QueueEmpty:
                        break
                    
                    indice_atual = await obter_indice()
                    if indice_atual % 10 == 0 or indice_atual == len(produtos_info):
                        print(f"  [W{worker_id}] [{indice_atual}/{len(produtos_info)}] {prod_info['codigo']}")
                    
                    produto = await self.extrair_detalhes_produto(worker_page, prod_info)
                    
                    # Verifica cache
                    eh_novo, preco_alterado = self.cache.comparar_precos(produto)
                    
                    if eh_novo:
                        self.produtos_novos += 1
                        self.cache.salvar_produto(produto, False)
                    elif preco_alterado:
                        self.produtos_atualizados += 1
                        self.cache.salvar_produto(produto, True)
                        print(f"  [ATUALIZADO] {produto.codigo}: {self.cache.obter_produto(produto.codigo)['valor']} -> {produto.valor}")
                    else:
                        self.produtos_sem_alteracao += 1
                    
                    async with resultado_lock:
                        self.produtos.append(produto)
            
            pages_extracao = [await context.new_page() for _ in range(workers_qtd)]
            
            try:
                tarefas = [
                    asyncio.create_task(processar_produto(i + 1, pages_extracao[i]))
                    for i in range(workers_qtd)
                ]
                await asyncio.gather(*tarefas)
            finally:
                for p in pages_extracao:
                    try:
                        await p.close()
                    except:
                        pass
            
            await browser.close()
        
        duracao = time.perf_counter() - inicio
        
        print(f"\n" + "=" * 70)
        print(f"[FIM] {len(self.produtos)} produtos processados em {duracao:.1f}s")
        print(f"      Velocidade: {len(self.produtos)/(duracao/60):.1f} produtos/min")
        print(f"\n[RESUMO CACHE]")
        print(f"      Novos produtos: {self.produtos_novos}")
        print(f"      Precos alterados: {self.produtos_atualizados}")
        print(f"      Sem alteracao: {self.produtos_sem_alteracao}")
        print("=" * 70)
        
        self.cache.fechar()
        return self.produtos

def exportar_csv(produtos: List[ProdutoZeinimport], sufixo: str = ""):
    if not produtos:
        print("[AVISO] Nenhum produto")
        return
    
    PASTA_PLANILHAS.mkdir(exist_ok=True)
    
    # Gera nome do arquivo com data
    data_atual = datetime.now().strftime("%Y-%m-%d")
    nome_arquivo = f"fornecedor_zeinimport_{data_atual}{sufixo}.csv"
    caminho = PASTA_PLANILHAS / nome_arquivo
    
    with open(caminho, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=produtos[0].to_dict().keys(), delimiter=';')
        writer.writeheader()
        for p in produtos:
            writer.writerow(p.to_dict())
    
    print(f"\n[CSV] {len(produtos)} produtos -> {caminho}")

def exportar_csv_do_cache():
    """Exporta CSV baseado no cache atual"""
    cache = CacheManager()
    produtos_cache = cache.obter_todos_produtos()
    
    if not produtos_cache:
        print("[AVISO] Cache vazio")
        cache.fechar()
        return
    
    produtos = [ProdutoZeinimport(**{k: v for k, v in p.items() if k in ProdutoZeinimport.__dataclass_fields__}) for p in produtos_cache]
    exportar_csv(produtos)
    
    # Exporta apenas produtos com preco alterado
    produtos_alterados = [ProdutoZeinimport(**{k: v for k, v in p.items() if k in ProdutoZeinimport.__dataclass_fields__}) 
                          for p in produtos_cache if p.get('preco_alterado')]
    if produtos_alterados:
        exportar_csv(produtos_alterados, "_alteracoes")
        print(f"[CSV ALTERACOES] {len(produtos_alterados)} produtos com preco alterado")
    
    cache.fechar()

def job_coleta_diaria():
    """Funcao executada diariamente as 04:00"""
    print(f"\n{'='*70}")
    print(f"[AGENDAMENTO] Coleta diaria iniciada em {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}\n")
    
    async def executar():
        coletor = ColetorZeinimportV11()
        await coletor.coletar(limite=None)  # Coleta todos
        exportar_csv_do_cache()
    
    asyncio.run(executar())
    
    print(f"\n{'='*70}")
    print(f"[AGENDAMENTO] Coleta diaria finalizada em {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}\n")

def iniciar_agendamento():
    """Inicia agendamento para 04:00 diariamente"""
    schedule.every().day.at("04:00").do(job_coleta_diaria)
    
    print(f"[AGENDAMENTO] Configurado para executar todos os dias as 04:00 AM")
    print(f"[AGENDAMENTO] Aguardando... (Pressione Ctrl+C para cancelar)")
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Verifica a cada minuto
    except KeyboardInterrupt:
        print("\n[AGENDAMENTO] Encerrado pelo usuario")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Coletor Zeinimport v11")
    parser.add_argument("--limite", type=int, default=None, help="Limite de produtos (padrao: sem limite)")
    parser.add_argument("--agendar", action="store_true", help="Inicia agendamento diario as 04:00")
    parser.add_argument("--exportar-cache", action="store_true", help="Exporta CSV do cache existente")
    args = parser.parse_args()
    
    if args.agendar:
        iniciar_agendamento()
    elif args.exportar_cache:
        exportar_csv_do_cache()
    else:
        # Execucao normal
        coletor = ColetorZeinimportV11()
        produtos = asyncio.run(coletor.coletar(limite=args.limite))
        
        if produtos:
            exportar_csv_do_cache()
            print(f"\n[SUCESSO] {len(produtos)} produtos processados!")
        else:
            print("\n[ERRO] Nenhum produto coletado")
