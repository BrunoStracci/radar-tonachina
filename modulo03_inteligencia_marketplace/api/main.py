"""
API REST - FastAPI para Sistema de Consolidação de Fornecedores

Endpoints:
- POST /consolidar - Consolida fornecedores
- POST /categorizar-lote - Categoriza produtos já consolidados usando ML
- POST /buscar - Busca semântica por texto
- POST /matching - Matching com marketplace (texto)
- POST /matching-visual - Matching visual por imagem (CLIP)
- GET /produtos - Lista produtos
- GET /produtos/{id} - Busca produto por ID
- GET /categorias - Lista categorias
- GET /estatisticas - Estatísticas do sistema
- POST /cache/invalidar - Invalida cache de embeddings
- GET /health - Health check detalhado
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from pathlib import Path
from datetime import datetime, timedelta
import sys
import os

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.services.pipeline_consolidacao import PipelineConsolidacao
from modulo03_inteligencia_marketplace.adapters.database.database_vetorial import (
    DatabaseVetorial,
    QueryOptimizer
)
from modulo03_inteligencia_marketplace.adapters.database.cache_embeddings import (
    CacheEmbeddings,
    CategorizadorComCache
)
from modulo03_inteligencia_marketplace.core.produto_unificado import ProdutoUnificado
from modulo03_inteligencia_marketplace.api.auth import (
    authenticate_user,
    create_access_token,
    create_refresh_token,
    get_current_active_user,
    require_admin,
    require_user,
    User,
    Token
)
from modulo03_inteligencia_marketplace.api.rate_limiter import rate_limiter, rate_limit_dependency
from modulo03_inteligencia_marketplace.api.validators import validator
from modulo03_inteligencia_marketplace.config.config import settings, get_settings

# ==================== INICIALIZAÇÃO ====================

app = FastAPI(
    title="API Consolidação de Fornecedores",
    description="API REST para consolidação, categorização e busca de produtos de múltiplos fornecedores",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS - Whitelist de origens permitidas (via settings)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,  # ✅ Whitelist do .env
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Instâncias globais (inicializadas no startup)
pipeline: Optional[PipelineConsolidacao] = None
cache_embeddings: Optional[CacheEmbeddings] = None
query_optimizer: Optional[QueryOptimizer] = None


@app.on_event("startup")
async def startup_event():
    """Inicializa componentes na startup"""
    global pipeline, cache_embeddings, query_optimizer
    
    print("🚀 Inicializando API...")
    
    # Pipeline (usando settings)
    pipeline = PipelineConsolidacao(
        caminho_categorias_shopee=settings.get_absolute_path(settings.CATEGORIAS_SHOPEE_PATH),
        caminho_categorias_ml=settings.get_absolute_path(settings.CATEGORIAS_ML_PATH),
        caminho_db_vetorial=settings.get_absolute_path(settings.DATABASE_PATH),
        usar_clip=settings.USAR_CLIP
    )
    
    # Cache (usando settings)
    cache_embeddings = CacheEmbeddings(
        caminho_db=settings.get_absolute_path(settings.CACHE_DB_PATH),
        pool_size=settings.CACHE_POOL_SIZE
    )
    
    # Query optimizer
    query_optimizer = QueryOptimizer(pipeline.db_vetorial)
    
    print("✓ API pronta!")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup na shutdown"""
    if cache_embeddings:
        cache_embeddings.exportar_estatisticas_diarias()
        cache_embeddings.fechar()
    
    print("✓ API encerrada")


# ==================== MODELS ====================

class ArquivoFornecedor(BaseModel):
    """Modelo para arquivo de fornecedor"""
    caminho: str = Field(..., description="Caminho do arquivo CSV")
    fornecedor: str = Field(..., description="Nome do fornecedor (emilar, clink, zeinimport)")


class ConsolidarRequest(BaseModel):
    """Request para consolidação"""
    arquivos: List[ArquivoFornecedor]
    categorizar: bool = Field(True, description="Categorizar automaticamente")
    indexar: bool = Field(True, description="Indexar em database vetorial")
    usar_cache: bool = Field(True, description="Usar cache de embeddings")


class BuscarRequest(BaseModel):
    """Request para busca semântica"""
    query: str = Field(..., description="Texto de busca")
    n_resultados: int = Field(10, ge=1, le=100, description="Número de resultados")
    fornecedor: Optional[str] = Field(None, description="Filtrar por fornecedor")
    preco_min: Optional[float] = Field(None, description="Preço mínimo")
    preco_max: Optional[float] = Field(None, description="Preço máximo")


class MatchingRequest(BaseModel):
    """Request para matching com marketplace"""
    titulo_produto: str = Field(..., description="Título do produto marketplace")
    preco_marketplace: float = Field(..., description="Preço no marketplace")
    marketplace: str = Field(..., description="Nome do marketplace (shopee, mercado_livre)")
    categoria: Optional[str] = Field(None, description="Categoria do produto")
    margem_minima: float = Field(0.4, description="Margem mínima desejada (0-1)")
    n_resultados: int = Field(10, ge=1, le=50)


class ProdutoResponse(BaseModel):
    """Response de produto"""
    id_interno: str
    fornecedor: str
    titulo: str
    preco: float
    sku: Optional[str]
    ean13: Optional[str]
    categoria_shopee: Optional[str]
    categoria_ml: Optional[str]
    url_imagem: Optional[str]
    score_categorizacao: Optional[float]


class MatchingCandidato(BaseModel):
    """Candidato de matching"""
    id_produto: str
    titulo: str
    fornecedor: str
    preco_fornecedor: float
    preco_marketplace: float
    margem_pct: float
    similaridade_pct: float
    score_final: float
    url_imagem: Optional[str]


class CategorizarLoteRequest(BaseModel):
    """Request para categorização em lote de produtos já consolidados"""
    ids_produtos: Optional[List[str]] = Field(None, description="IDs específicos para categorizar. Se vazio, categoriza todos")
    usar_imagem: bool = Field(False, description="Usar CLIP para análise de imagem (mais lento)")
    force_reprocess: bool = Field(False, description="Forçar reprocessamento mesmo se já categorizado")


class ProdutoCategorizado(BaseModel):
    """Produto com resultado da categorização"""
    id_interno: str
    titulo: str
    categoria_shopee: Optional[str]
    score_shopee: Optional[float]
    categoria_ml: Optional[str]
    score_ml: Optional[float]
    requer_revisao: bool
    metodo: str


class CategorizarLoteResponse(BaseModel):
    """Response da categorização em lote"""
    status: str
    total_processado: int
    categorizados: int
    requerem_revisao: int
    taxa_sucesso: float
    produtos: List[ProdutoCategorizado]
    tempo_segundos: float
    timestamp: str


class MatchingVisualRequest(BaseModel):
    """Request para matching visual por imagem"""
    url_imagem: str = Field(..., description="URL da imagem do produto marketplace")
    titulo: Optional[str] = Field(None, description="Título do produto (opcional, para score combinado)")
    threshold: float = Field(70.0, ge=0, le=100, description="Score mínimo de similaridade visual")
    top_k: int = Field(5, ge=1, le=20, description="Número máximo de resultados")
    peso_visual: float = Field(1.0, ge=0, le=1, description="Peso do score visual (1.0 = apenas visual)")
    peso_texto: float = Field(0.0, ge=0, le=1, description="Peso do score de texto (0.0 = sem texto)")


class MatchVisual(BaseModel):
    """Match visual individual"""
    id_produto: str
    titulo: str
    fornecedor: str
    score_visual: float
    score_texto: Optional[float]
    score_combinado: float
    metodo: str  # "visual_only", "text_only", "hybrid"
    url_imagem: str
    preco_custo: Optional[float]


class MatchingVisualResponse(BaseModel):
    """Response do matching visual"""
    status: str
    url_imagem_query: str
    total_matches: int
    matches: List[MatchVisual]
    tempo_segundos: float
    timestamp: str


class PrecoSugerirRequest(BaseModel):
    """Request para sugestão de preço"""
    produto_id: str = Field(..., description="ID do produto")
    custo: float = Field(..., gt=0, description="Custo de aquisição")
    custo_operacional: float = Field(0.0, ge=0, description="Custos operacionais (frete, embalagem)")
    estrategia: str = Field("preco_medio_mercado", description="Estratégia: maximizar_margem, maximizar_volume, preco_competitivo, preco_medio_mercado, penetracao, skimming")
    margem_minima: float = Field(0.15, ge=0, le=0.5, description="Margem mínima desejada (0-1)")
    margem_ideal: float = Field(0.25, ge=0, le=0.6, description="Margem ideal (0-1)")
    marketplace: str = Field("mercado_livre", description="marketplace ou mercado_livre")


class PrecoSugerirResponse(BaseModel):
    """Response de sugestão de preço"""
    status: str
    produto_id: str
    preco_sugerido: float
    preco_minimo: float
    preco_maximo: float
    margem_bruta: float
    margem_liquida: float
    lucro_estimado: float
    estrategia: str
    posicao_mercado: str
    confianca: float
    justificativa: str
    riscos: List[str]
    proximos_passos: List[str]
    dados_mercado: Optional[Dict] = None


class PrecoColetarRequest(BaseModel):
    """Request para coletar preços de mercado"""
    titulo: str = Field(..., description="Título do produto")
    ean: Optional[str] = Field(None, description="Código EAN (opcional)")
    marketplaces: List[str] = Field(["mercado_livre"], description="Lista de marketplaces")


class PrecoMercadoResponse(BaseModel):
    """Response de preços de mercado"""
    status: str
    titulo: str
    ean: Optional[str]
    preco_minimo: float
    preco_maximo: float
    preco_medio: float
    preco_mediana: float
    numero_concorrentes: int
    margem_maxima_teorica: float
    dispersao_preco: float
    precos: List[Dict]
    data_coleta: str


class AlertaResponse(BaseModel):
    """Response de alerta"""
    id: str
    tipo: str
    prioridade: str
    titulo: str
    mensagem: str
    produto_id: str
    produto_titulo: str
    dados_relacionados: Dict
    data_criacao: str
    lido: bool


@app.get("/")
async def root():
    """Endpoint raiz - Público"""
    return {
        "nome": "API Consolidação de Fornecedores",
        "versao": "1.0.0",
        "status": "online",
        "documentacao": "/docs",
        "autenticacao": "JWT Bearer Token"
    }


@app.post("/auth/login", response_model=Token)
async def login(username: str = Query(...), password: str = Query(...)):
    """Login - Retorna access token e refresh token"""
    user = authenticate_user(username, password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role}
    )
    refresh_token = create_refresh_token(
        data={"sub": user.username, "role": user.role}
    )
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer"
    )


@app.get("/health")
async def health_check():
    """
    Health check detalhado
    
    Verifica status de todos os componentes críticos
    """
    from modulo03_inteligencia_marketplace.adapters.database.simple_auth import get_simple_auth
    
    status = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "ambiente": settings.ENVIRONMENT,
        "componentes": {}
    }
    
    # 1. Pipeline
    try:
        status["componentes"]["pipeline"] = {
            "status": "ok" if pipeline is not None else "não inicializado",
            "produtos_carregados": len(pipeline.consolidador.produtos_unificados) if pipeline else 0
        }
    except Exception as e:
        status["componentes"]["pipeline"] = {"status": "erro", "detalhes": str(e)}
    
    # 2. Cache
    try:
        status["componentes"]["cache"] = {
            "status": "ok" if cache_embeddings is not None else "não inicializado",
            "hits": cache_embeddings.cache_hits if cache_embeddings else 0,
            "misses": cache_embeddings.cache_misses if cache_embeddings else 0
        }
    except Exception as e:
        status["componentes"]["cache"] = {"status": "erro", "detalhes": str(e)}
    
    # 3. Database Vetorial
    try:
        if pipeline and pipeline.db_vetorial:
            db_stats = pipeline.db_vetorial.obter_estatisticas()
            status["componentes"]["database_vetorial"] = {
                "status": "ok",
                "total_produtos": db_stats.get("total_produtos_texto", 0)
            }
        else:
            status["componentes"]["database_vetorial"] = {"status": "não inicializado"}
    except Exception as e:
        status["componentes"]["database_vetorial"] = {"status": "erro", "detalhes": str(e)}
    
    # 4. Auth
    try:
        auth = get_simple_auth()
        auth_stats = auth.get_stats()
        status["componentes"]["auth"] = {
            "status": "ok",
            "needs_password_change": auth_stats.get("needs_password_change", False),
            "created_at": auth_stats.get("created_at")
        }
    except Exception as e:
        status["componentes"]["auth"] = {"status": "erro", "detalhes": str(e)}
    
    # Determina status global
    componentes_ok = all(
        comp.get("status") == "ok" 
        for comp in status["componentes"].values()
    )
    
    if not componentes_ok:
        status["status"] = "degraded"
    
    return status


@app.post("/consolidar")
async def consolidar_fornecedores(
    req: Request,
    request: ConsolidarRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_admin)  # ✅ Apenas admin
):
    """
    Consolida dados de múltiplos fornecedores
    
    **Requer**: Role admin
    
    Processa CSVs, categoriza e indexa produtos
    """
    # ✅ Rate limiting específico para este endpoint
    await rate_limiter.check_rate_limit(req, "consolidar_per_hour", current_user.username)
    
    if not pipeline:
        raise HTTPException(status_code=500, detail="Pipeline não inicializado")
    
    # ✅ Valida arquivos e fornecedores
    arquivos_validados = []
    allowed_dirs = [
        str(ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "planilhas"),
        str(ROOT_DIR / "dados")
    ]
    
    for arquivo in request.arquivos:
        # Valida caminho
        path = validator.validate_file_path(arquivo.caminho, allowed_dirs)
        # Valida fornecedor
        fornecedor = validator.validate_fornecedor(arquivo.fornecedor)
        arquivos_validados.append((path, fornecedor))
    
    # Converte para formato esperado
    arquivos = [(Path(a.caminho), a.fornecedor) for a in request.arquivos]
    
    # Valida arquivos
    for caminho, _ in arquivos:
        if not caminho.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Arquivo não encontrado: {caminho}"
            )
    
    try:
        # Processa
        if request.usar_cache and cache_embeddings:
            # Com cache
            stats = await _processar_com_cache_async(arquivos, request)
        else:
            # Sem cache
            stats = pipeline.processar_fornecedores(
                arquivos=arquivos,
                categorizar=request.categorizar,
                indexar=request.indexar
            )
        
        # Exporta em background
        background_tasks.add_task(
            pipeline.exportar_resultados,
            caminho_json=ROOT_DIR / "dados" / "produtos_unificados.json",
            caminho_csv=ROOT_DIR / "dados" / "produtos_unificados.csv"
        )
        
        return {
            "status": "sucesso",
            "estatisticas": stats,
            "timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def _processar_com_cache_async(arquivos, request):
    """Processa usando cache (versão async)"""
    # Consolida
    stats = pipeline.consolidador.processar_multiplos_csvs(arquivos)
    
    # Categoriza com cache
    if request.categorizar and pipeline.consolidador.produtos_unificados:
        categorizador_cache = CategorizadorComCache(
            categorizador_ml=pipeline.categorizador,
            cache=cache_embeddings
        )
        
        for produto in pipeline.consolidador.produtos_unificados:
            categorizador_cache.categorizar_produto_com_cache(produto)
    
    # Indexa
    if request.indexar and pipeline.consolidador.produtos_unificados:
        pipeline.db_vetorial.adicionar_produtos_lote(
            produtos=pipeline.consolidador.produtos_unificados,
            batch_size=100
        )
    
    return stats


@app.get("/produtos", response_model=List[ProdutoResponse])
async def listar_produtos(
    fornecedor: Optional[str] = Query(None, description="Filtrar por fornecedor"),
    limite: int = Query(100, ge=1, le=1000, description="Número máximo de resultados")
):
    """Lista produtos consolidados"""
    if not pipeline or not pipeline.consolidador.produtos_unificados:
        return []
    
    produtos = pipeline.consolidador.produtos_unificados
    
    # Filtra por fornecedor
    if fornecedor:
        produtos = [p for p in produtos if p.fornecedor.lower() == fornecedor.lower()]
    
    # Limita resultados
    produtos = produtos[:limite]
    
    # Converte para response
    return [
        ProdutoResponse(
            id_interno=p.id_interno,
            fornecedor=p.fornecedor,
            titulo=p.titulo,
            preco=p.preco.preco_efetivo(),
            sku=p.codigos.sku_fornecedor,
            ean13=p.codigos.ean13,
            categoria_shopee=p.categorizacao.categoria_shopee,
            categoria_ml=p.categorizacao.categoria_ml,
            url_imagem=p.imagens.imagem_principal,
            score_categorizacao=(p.categorizacao.score_shopee or 0 + p.categorizacao.score_ml or 0) / 2
        )
        for p in produtos
    ]


@app.get("/produtos/{id_interno}")
async def obter_produto(id_interno: str):
    """Busca produto por ID interno"""
    if not pipeline:
        raise HTTPException(status_code=500, detail="Pipeline não inicializado")
    
    produto = pipeline.obter_produto_por_id(id_interno)
    
    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    
    return produto.to_dict()


@app.post("/buscar")
async def buscar_produtos(request: BuscarRequest):
    """
    Busca semântica de produtos
    
    Usa embeddings para encontrar produtos similares ao texto de busca
    """
    if not pipeline or not query_optimizer:
        raise HTTPException(status_code=500, detail="Sistema não inicializado")
    
    # Prepara filtros
    filtros = {}
    if request.fornecedor:
        filtros['fornecedor'] = request.fornecedor
    
    # Busca
    resultados = pipeline.db_vetorial.buscar_por_texto(
        query_texto=request.query,
        modelo_embedding=pipeline.categorizador.modelo_texto,
        n_resultados=request.n_resultados,
        filtros=filtros if filtros else None
    )
    
    # Filtra por preço se especificado
    if request.preco_min or request.preco_max:
        resultados_filtrados = []
        for r in resultados:
            preco = r['metadados'].get('preco', 0)
            if request.preco_min and preco < request.preco_min:
                continue
            if request.preco_max and preco > request.preco_max:
                continue
            resultados_filtrados.append(r)
        resultados = resultados_filtrados
    
    return {
        "query": request.query,
        "total_resultados": len(resultados),
        "resultados": resultados
    }


@app.post("/matching", response_model=List[MatchingCandidato])
async def matching_marketplace(request: MatchingRequest):
    """
    Matching de produto marketplace com fornecedores
    
    Encontra produtos similares nos fornecedores que atendem margem mínima
    """
    if not query_optimizer:
        raise HTTPException(status_code=500, detail="Query optimizer não inicializado")
    
    # Calcula preço máximo do fornecedor (baseado na margem)
    preco_max_fornecedor = request.preco_marketplace * (1 - request.margem_minima)
    
    # Busca candidatos
    candidatos = query_optimizer.buscar_produtos_marketplace(
        query_texto=request.titulo_produto,
        modelo_embedding=pipeline.categorizador.modelo_texto,
        marketplace=request.marketplace,
        categoria=request.categoria,
        preco_max=preco_max_fornecedor,
        n_resultados=request.n_resultados
    )
    
    # Formata resposta
    resultado = []
    for candidato in candidatos:
        preco_fornecedor = candidato['metadados']['preco']
        margem = ((request.preco_marketplace - preco_fornecedor) / request.preco_marketplace) * 100
        score_final = (candidato['similaridade'] + margem) / 2
        
        resultado.append(
            MatchingCandidato(
                id_produto=candidato['id'],
                titulo=candidato['metadados']['titulo'],
                fornecedor=candidato['metadados']['fornecedor'],
                preco_fornecedor=preco_fornecedor,
                preco_marketplace=request.preco_marketplace,
                margem_pct=round(margem, 2),
                similaridade_pct=round(candidato['similaridade'], 2),
                score_final=round(score_final, 2),
                url_imagem=candidato['metadados'].get('tem_imagem')
            )
        )
    
    # Ordena por score final
    resultado.sort(key=lambda x: x.score_final, reverse=True)
    
    return resultado


@app.get("/categorias/{marketplace}")
async def listar_categorias(marketplace: str):
    """Lista categorias de um marketplace"""
    if marketplace.lower() == "shopee":
        categorias = pipeline.categorizador.categorias_shopee
    elif marketplace.lower() in ["mercado_livre", "ml"]:
        categorias = pipeline.categorizador.categorias_ml
    else:
        raise HTTPException(status_code=400, detail="Marketplace inválido (use: shopee, mercado_livre)")
    
    return {
        "marketplace": marketplace,
        "total_categorias": len(categorias),
        "categorias": categorias
    }


@app.get("/estatisticas")
async def obter_estatisticas():
    """Retorna estatísticas do sistema"""
    stats = {}
    
    # Estatísticas do consolidador
    if pipeline and pipeline.consolidador.produtos_unificados:
        stats['produtos'] = pipeline.consolidador.obter_estatisticas()
    
    # Estatísticas do database vetorial
    if pipeline:
        stats['database_vetorial'] = pipeline.db_vetorial.obter_estatisticas()
    
    # Estatísticas do cache
    if cache_embeddings:
        stats['cache_embeddings'] = cache_embeddings.obter_estatisticas()
    
    return stats


@app.post("/cache/invalidar")
async def invalidar_cache(
    fornecedor: Optional[str] = Query(None, description="Fornecedor a invalidar"),
    id_produto: Optional[str] = Query(None, description="ID do produto a invalidar")
):
    """Invalida cache de embeddings"""
    if not cache_embeddings:
        raise HTTPException(status_code=500, detail="Cache não inicializado")
    
    if id_produto:
        cache_embeddings.invalidar_produto(id_produto)
        return {"status": "sucesso", "invalidado": "produto", "id": id_produto}
    
    elif fornecedor:
        cache_embeddings.invalidar_fornecedor(fornecedor)
        return {"status": "sucesso", "invalidado": "fornecedor", "nome": fornecedor}
    
    else:
        raise HTTPException(
            status_code=400,
            detail="Especifique 'fornecedor' ou 'id_produto'"
        )


@app.post("/cache/limpar")
async def limpar_cache_antigo(dias: int = Query(30, ge=1, le=365)):
    """Remove embeddings não acessados há X dias"""
    if not cache_embeddings:
        raise HTTPException(status_code=500, detail="Cache não inicializado")
    
    linhas_removidas = cache_embeddings.limpar_cache_antigo(dias)
    
    return {
        "status": "sucesso",
        "linhas_removidas": linhas_removidas,
        "dias_inatividade": dias
    }


@app.post("/categorizar-lote", response_model=CategorizarLoteResponse)
async def categorizar_lote(
    request: CategorizarLoteRequest,
    current_user: User = Depends(require_admin)
):
    """
    Categoriza produtos já consolidados usando ML
    
    **Requer**: Role admin
    
    Usa embeddings de texto (Sentence Transformer) e opcionalmente imagem (CLIP)
    para categorizar produtos nos taxonomias da Shopee e Mercado Livre.
    
    **Fluxo**:
    1. Seleciona produtos (todos ou IDs específicos)
    2. Gera embeddings de texto/título
    3. Compara com embeddings de categorias pré-computadas
    4. Retorna top categorias com scores de similaridade
    
    **Cache**: Resultados são cacheados automaticamente. Use `force_reprocess=True` para recalcular.
    """
    import time
    
    if not pipeline or not pipeline.consolidador.produtos_unificados:
        raise HTTPException(status_code=400, detail="Nenhum produto consolidado disponível")
    
    inicio = time.time()
    
    # Seleciona produtos
    produtos_para_categorizar = []
    for p in pipeline.consolidador.produtos_unificados:
        # Se IDs especificados, filtra
        if request.ids_produtos and p.id_interno not in request.ids_produtos:
            continue
        # Se não force_reprocess, pula já categorizados
        if not request.force_reprocess and p.categorizacao.categoria_shopee:
            continue
        produtos_para_categorizar.append(p)
    
    total = len(produtos_para_categorizar)
    if total == 0:
        raise HTTPException(status_code=400, detail="Nenhum produto para categorizar (todos já categorizados ou IDs inválidos)")
    
    # Categoriza
    stats = pipeline.categorizador.categorizar_lote(
        produtos=produtos_para_categorizar,
        usar_imagem=request.usar_imagem,
        mostrar_progresso=False  # API não mostra progresso no console
    )
    
    # Monta response
    produtos_response = []
    for p in produtos_para_categorizar:
        produtos_response.append(
            ProdutoCategorizado(
                id_interno=p.id_interno,
                titulo=p.titulo,
                categoria_shopee=p.categorizacao.categoria_shopee,
                score_shopee=p.categorizacao.score_shopee,
                categoria_ml=p.categorizacao.categoria_ml,
                score_ml=p.categorizacao.score_ml,
                requer_revisao=p.categorizacao.requer_revisao,
                metodo=p.categorizacao.metodo_categorizacao or "sentence_transformer"
            )
        )
    
    tempo_total = time.time() - inicio
    
    return CategorizarLoteResponse(
        status="sucesso",
        total_processado=total,
        categorizados=stats['categorizados'],
        requerem_revisao=stats['requerem_revisao'],
        taxa_sucesso=stats['taxa_sucesso'],
        produtos=produtos_response,
        tempo_segundos=round(tempo_total, 2),
        timestamp=datetime.now().isoformat()
    )


@app.post("/matching-visual", response_model=MatchingVisualResponse)
async def matching_visual(
    request: MatchingVisualRequest,
    current_user: User = Depends(require_user)
):
    """
    Matching visual de produtos usando CLIP
    
    **Requer**: Role user
    
    Encontra produtos dos fornecedores que são visualmente similares à imagem de query.
    Usa embeddings visuais do CLIP para comparar imagens.
    
    **Fluxo**:
    1. Download da imagem de query
    2. Gera embedding visual com CLIP
    3. Compara com imagens dos produtos consolidados
    4. Retorna matches ordenados por similaridade
    
    **Score Combinado**:
    - Se `titulo` fornecido: score = (visual * peso_visual) + (texto * peso_texto)
    - Se apenas imagem: score = visual (100%)
    
    **Use cases**:
    - Encontrar mesmo produto com títulos diferentes
    - Validar matching por texto com evidência visual
    - Descobrir produtos visualmente similares
    """
    import time
    from modulo03_inteligencia_marketplace.services.pareador_visual import get_pareador_visual
    
    if not pipeline or not pipeline.consolidador.produtos_unificados:
        raise HTTPException(status_code=400, detail="Nenhum produto consolidado disponível")
    
    inicio = time.time()
    pareador = get_pareador_visual()
    
    # Se tem título, usa matching combinado
    if request.titulo and request.peso_texto > 0:
        matches = pareador.comparar_produto_marketplace(
            url_imagem_marketplace=request.url_imagem,
            titulo_marketplace=request.titulo,
            produtos_fornecedor=pipeline.consolidador.produtos_unificados,
            peso_visual=request.peso_visual,
            peso_texto=request.peso_texto,
            threshold=request.threshold
        )
    else:
        # Apenas visual
        matches = pareador.encontrar_matches_visuais(
            url_imagem_query=request.url_imagem,
            produtos_candidatos=pipeline.consolidador.produtos_unificados,
            threshold=request.threshold,
            top_k=request.top_k
        )
    
    tempo_total = time.time() - inicio
    
    # Converte para response format
    matches_response = []
    for m in matches:
        matches_response.append(
            MatchVisual(
                id_produto=m['id_produto'],
                titulo=m['titulo'],
                fornecedor=m['fornecedor'],
                score_visual=m.get('score_visual', m.get('score_combinado', 0)),
                score_texto=m.get('score_texto'),
                score_combinado=m.get('score_combinado', m.get('score_visual', 0)),
                metodo=m.get('metodo', 'visual_only'),
                url_imagem=m['url_imagem'],
                preco_custo=m.get('preco_custo')
            )
        )
    
    return MatchingVisualResponse(
        status="sucesso",
        url_imagem_query=request.url_imagem,
        total_matches=len(matches_response),
        matches=matches_response,
        tempo_segundos=round(tempo_total, 2),
        timestamp=datetime.now().isoformat()
    )


@app.post("/preco/coletar", response_model=PrecoMercadoResponse)
async def coletar_precos(
    request: PrecoColetarRequest,
    current_user: User = Depends(require_user)
):
    """
    Coleta preços de concorrentes para um produto
    
    **Requer**: Role user
    
    Busca preços atuais de produtos similares nos marketplaces configurados.
    Retorna estatísticas: min, max, média, mediana, número de concorrentes.
    """
    from modulo03_inteligencia_marketplace.services.coletor_preco import coletar_precos_produto
    
    try:
        dados_mercado = await coletar_precos_produto(
            titulo=request.titulo,
            ean=request.ean,
            usar_cache=True
        )
        
        return PrecoMercadoResponse(
            status="sucesso",
            titulo=dados_mercado.titulo,
            ean=dados_mercado.ean,
            preco_minimo=dados_mercado.preco_minimo,
            preco_maximo=dados_mercado.preco_maximo,
            preco_medio=dados_mercado.preco_medio,
            preco_mediana=dados_mercado.preco_mediana,
            numero_concorrentes=dados_mercado.numero_concorrentes,
            margem_maxima_teorica=dados_mercado.margem_maxima,
            dispersao_preco=dados_mercado.dispersao_preco,
            precos=[{
                "marketplace": p.marketplace,
                "vendedor": p.vendedor,
                "preco": p.preco,
                "avaliacao": p.avaliacao,
                "vendas": p.vendas
            } for p in dados_mercado.precos],
            data_coleta=dados_mercado.data_coleta.isoformat()
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao coletar preços: {str(e)}")


@app.post("/preco/sugerir", response_model=PrecoSugerirResponse)
async def sugerir_preco(
    request: PrecoSugerirRequest,
    current_user: User = Depends(require_user)
):
    """
    Sugere preço ótimo para um produto
    
    **Requer**: Role user
    
    Analisa dados de mercado e sugere preço baseado na estratégia escolhida.
    Considera custos, margens desejadas e posicionamento competitivo.
    
    **Estratégias**:
    - `maximizar_margem`: Preço alto, foco em lucro
    - `maximizar_volume`: Preço baixo, foco em vendas
    - `preco_competitivo`: Abaixo da média do mercado
    - `preco_medio_mercado` (padrão): Equilíbrio entre margem e competitividade
    - `penetracao`: Preço agressivo para entrar no mercado
    - `skimming`: Preço premium
    """
    from modulo03_inteligencia_marketplace.services.coletor_preco import coletar_precos_produto
    from modulo03_inteligencia_marketplace.services.sugestor_preco import SugestorPreco, EstrategiaPreco
    
    try:
        # Primeiro coleta dados de mercado
        dados_mercado = await coletar_precos_produto(
            titulo=f"Produto {request.produto_id}",
            ean=None,
            usar_cache=True
        )
        
        # Mapeia string para enum
        estrategia_map = {
            "maximizar_margem": EstrategiaPreco.MAXIMIZAR_MARGEM,
            "maximizar_volume": EstrategiaPreco.MAXIMIZAR_VOLUME,
            "preco_competitivo": EstrategiaPreco.PRECO_COMPETITIVO,
            "preco_medio_mercado": EstrategiaPreco.PRECO_MEDIO_MERCADO,
            "penetracao": EstrategiaPreco.PENETRACAO,
            "skimming": EstrategiaPreco.SKIMMING
        }
        
        estrategia = estrategia_map.get(request.estrategia, EstrategiaPreco.PRECO_MEDIO_MERCADO)
        
        # Gera sugestão
        sugestor = SugestorPreco()
        sugestao = sugestor.sugerir_preco(
            custo_produto=request.custo,
            dados_mercado=dados_mercado,
            estrategia=estrategia,
            margem_minima_desejada=request.margem_minima,
            margem_ideal=request.margem_ideal,
            custo_operacional=request.custo_operacional,
            marketplace=request.marketplace
        )
        
        return PrecoSugerirResponse(
            status="sucesso",
            produto_id=request.produto_id,
            preco_sugerido=sugestao.preco_sugerido,
            preco_minimo=sugestao.preco_minimo,
            preco_maximo=sugestao.preco_maximo,
            margem_bruta=sugestao.margem_bruta,
            margem_liquida=sugestao.margem_liquida,
            lucro_estimado=sugestao.lucro_estimado,
            estrategia=sugestao.estrategia,
            posicao_mercado=sugestao.posicao_mercado,
            confianca=sugestao.confianca,
            justificativa=sugestao.justificativa,
            riscos=sugestao.riscos,
            proximos_passos=sugestao.proximos_passos,
            dados_mercado={
                "preco_minimo": dados_mercado.preco_minimo,
                "preco_maximo": dados_mercado.preco_maximo,
                "preco_medio": dados_mercado.preco_medio,
                "numero_concorrentes": dados_mercado.numero_concorrentes
            } if dados_mercado.numero_concorrentes > 0 else None
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao sugerir preço: {str(e)}")


@app.get("/alertas", response_model=List[AlertaResponse])
async def listar_alertas(
    lido: Optional[bool] = Query(None),
    prioridade: Optional[str] = Query(None),
    produto_id: Optional[str] = Query(None),
    current_user: User = Depends(require_user)
):
    """
    Lista alertas de pricing
    
    **Requer**: Role user
    
    Retorna alertas gerados automaticamente pelo sistema:
    - Oportunidades de aumentar preço
    - Riscos de preço alto
    - Margens negativas ou baixas
    - Tendências de mercado
    
    Filtros opcionais: lido, prioridade, produto_id
    """
    from modulo03_inteligencia_marketplace.services.alertas import gerenciador_alertas, PrioridadeAlerta
    
    try:
        # Mapeia string para enum
        prioridade_enum = None
        if prioridade:
            prioridade_map = {
                "critica": PrioridadeAlerta.CRITICA,
                "alta": PrioridadeAlerta.ALTA,
                "media": PrioridadeAlerta.MEDIA,
                "baixa": PrioridadeAlerta.BAIXA
            }
            prioridade_enum = prioridade_map.get(prioridade.lower())
        
        alertas = gerenciador_alertas.listar_alertas(
            lido=lido,
            prioridade=prioridade_enum,
            produto_id=produto_id
        )
        
        return [
            AlertaResponse(
                id=a.id,
                tipo=a.tipo.value,
                prioridade=a.prioridade.value,
                titulo=a.titulo,
                mensagem=a.mensagem,
                produto_id=a.produto_id,
                produto_titulo=a.produto_titulo,
                dados_relacionados=a.dados_relacionados,
                data_criacao=a.data_criacao.isoformat(),
                lido=a.lido
            )
            for a in alertas
        ]
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao listar alertas: {str(e)}")


@app.post("/alertas/{alerta_id}/lido")
async def marcar_alerta_lido(
    alerta_id: str,
    current_user: User = Depends(require_user)
):
    """Marca alerta como lido"""
    from modulo03_inteligencia_marketplace.services.alertas import gerenciador_alertas
    
    gerenciador_alertas.marcar_lido(alerta_id, lido=True)
    
    return {"status": "sucesso", "alerta_id": alerta_id, "lido": True}


@app.get("/healthcheck")
async def healthcheck():
    """Verifica a saúde do sistema"""
    if not pipeline or not query_optimizer or not cache_embeddings:
        return {"status": "erro", "mensagem": "Sistema não inicializado"}
    
    try:
        # Verifica a conexão com o banco de dados
        pipeline.db_vetorial.testar_conexao()
        
        # Verifica a integridade do cache
        cache_embeddings.testar_integridade()
        
        return {"status": "ok"}
    
    except Exception as e:
        return {"status": "erro", "mensagem": str(e)}


# ==================== EXECUÇÃO ====================

if __name__ == "__main__":
    import uvicorn
    
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                   API REST - CONSOLIDAÇÃO DE FORNECEDORES                    ║
╚══════════════════════════════════════════════════════════════════════════════╝

Iniciando servidor FastAPI...

Documentação interativa:
  • Swagger UI: http://localhost:8000/docs
  • ReDoc: http://localhost:8000/redoc

Endpoints principais:
  • POST /consolidar - Consolida fornecedores
  • POST /categorizar-lote - Categoriza produtos já consolidados
  • POST /buscar - Busca semântica
  • POST /matching - Matching com marketplace (texto)
  • POST /matching-visual - Matching visual por imagem (CLIP)
  • POST /preco/coletar - Coleta preços de concorrentes
  • POST /preco/sugerir - Sugere preço ótimo
  • GET /alertas - Lista alertas de pricing
  • GET /produtos - Lista produtos
  • GET /estatisticas - Estatísticas do sistema
    """)
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
