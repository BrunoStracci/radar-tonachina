"""
API REST - FastAPI para Sistema de Consolidação de Fornecedores

Endpoints:
- POST /consolidar - Consolida fornecedores
- POST /categorizar-lote - Categoriza produtos já consolidados usando ML
- GET /produtos - Lista produtos
- GET /produtos/{id} - Busca produto por ID
- POST /buscar - Busca semântica por texto
- POST /matching - Matching com marketplace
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
  • POST /matching - Matching com marketplace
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
