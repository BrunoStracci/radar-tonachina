"""
Configuração Centralizada - Pydantic Settings

Funcionalidades:
- Carrega configurações de .env
- Validação automática de tipos
- Valores padrão sensatos
- Separação por ambiente (dev/staging/prod)
"""

from pydantic_settings import BaseSettings
from pydantic import Field, validator
from pathlib import Path
from typing import List, Optional
import os


class Settings(BaseSettings):
    """Configurações da aplicação"""
    
    # ==================== AMBIENTE ====================
    
    ENVIRONMENT: str = Field(
        default="development",
        description="Ambiente: development, staging, production"
    )
    
    DEBUG: bool = Field(
        default=True,
        description="Modo debug"
    )
    
    # ==================== SEGURANÇA ====================
    
    SECRET_KEY: str = Field(
        default="CHANGE_THIS_IN_PRODUCTION",
        description="Chave secreta para JWT"
    )
    
    ALGORITHM: str = Field(
        default="HS256",
        description="Algoritmo JWT"
    )
    
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        description="Expiração do access token (minutos)"
    )
    
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        default=7,
        description="Expiração do refresh token (dias)"
    )
    
    ALLOWED_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080", "http://127.0.0.1:3000"],
        description="Origens permitidas para CORS"
    )
    
    @validator("ALLOWED_ORIGINS", pre=True)
    def parse_allowed_origins(cls, v):
        """Parse ALLOWED_ORIGINS de string para lista"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    # ==================== API ====================
    
    API_HOST: str = Field(
        default="0.0.0.0",
        description="Host da API"
    )
    
    API_PORT: int = Field(
        default=8000,
        description="Porta da API"
    )
    
    API_WORKERS: int = Field(
        default=4,
        description="Número de workers"
    )
    
    # ==================== RATE LIMITING ====================
    
    RATE_LIMIT_IP_PER_MINUTE: int = Field(
        default=100,
        description="Limite de requests por minuto por IP"
    )
    
    RATE_LIMIT_IP_PER_HOUR: int = Field(
        default=1000,
        description="Limite de requests por hora por IP"
    )
    
    RATE_LIMIT_USER_PER_MINUTE: int = Field(
        default=200,
        description="Limite de requests por minuto por usuário"
    )
    
    RATE_LIMIT_USER_PER_HOUR: int = Field(
        default=5000,
        description="Limite de requests por hora por usuário"
    )
    
    RATE_LIMIT_CONSOLIDAR_PER_HOUR: int = Field(
        default=10,
        description="Limite de consolidações por hora"
    )
    
    # ==================== DATABASE ====================
    
    DATABASE_PATH: Path = Field(
        default=Path("dados/database_vetorial"),
        description="Caminho do ChromaDB"
    )
    
    CACHE_DB_PATH: Path = Field(
        default=Path("dados/cache_embeddings.db"),
        description="Caminho do cache SQLite"
    )
    
    CACHE_POOL_SIZE: int = Field(
        default=5,
        description="Tamanho do connection pool SQLite"
    )
    
    CACHE_TIMEOUT: int = Field(
        default=30,
        description="Timeout de conexão SQLite (segundos)"
    )
    
    # ==================== CATEGORIAS ====================
    
    CATEGORIAS_SHOPEE_PATH: Path = Field(
        default=Path("dados/shopee_categorias_hierarquia_completa.json"),
        description="Caminho das categorias Shopee"
    )
    
    CATEGORIAS_ML_PATH: Path = Field(
        default=Path("dados/mercado_livre_categorias_completo.json"),
        description="Caminho das categorias Mercado Livre"
    )
    
    CATEGORIAS_CACHE_PATH: Path = Field(
        default=Path("dados/cache_categorias_embeddings.pkl"),
        description="Cache de embeddings de categorias"
    )
    
    # ==================== MODELOS ML ====================
    
    USAR_CLIP: bool = Field(
        default=False,
        description="Usar CLIP para embeddings de imagem"
    )
    
    MODELO_TEXTO: str = Field(
        default="paraphrase-multilingual-mpnet-base-v2",
        description="Modelo de embeddings de texto"
    )
    
    MODELO_IMAGEM: str = Field(
        default="openai/clip-vit-base-patch32",
        description="Modelo de embeddings de imagem"
    )
    
    LAZY_LOAD_MODELS: bool = Field(
        default=True,
        description="Carregar modelos sob demanda (lazy loading)"
    )
    
    MODEL_CACHE_DIR: Optional[Path] = Field(
        default=Path("models_cache"),
        description="Diretório para cache de modelos"
    )
    
    # ==================== PERFORMANCE ====================
    
    BATCH_SIZE: int = Field(
        default=100,
        description="Tamanho do batch para processamento"
    )
    
    MAX_WORKERS: int = Field(
        default=4,
        description="Número máximo de workers para processamento paralelo"
    )
    
    TIMEOUT_SECONDS: int = Field(
        default=30,
        description="Timeout padrão para operações (segundos)"
    )
    
    CHROMADB_IMPL: str = Field(
        default="duckdb+parquet",
        description="Implementação do ChromaDB"
    )
    
    # ==================== LOGGING ====================
    
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Nível de log: DEBUG, INFO, WARNING, ERROR, CRITICAL"
    )
    
    LOG_FILE: Path = Field(
        default=Path("logs/api.log"),
        description="Arquivo de log"
    )
    
    LOG_MAX_BYTES: int = Field(
        default=10485760,  # 10MB
        description="Tamanho máximo do arquivo de log"
    )
    
    LOG_BACKUP_COUNT: int = Field(
        default=5,
        description="Número de backups de log"
    )
    
    LOG_JSON_FORMAT: bool = Field(
        default=True,
        description="Usar formato JSON para logs"
    )
    
    # ==================== DIRETÓRIOS ====================
    
    ALLOWED_UPLOAD_DIRS: List[Path] = Field(
        default=[
            Path("modulo02_motor_de_busca/dados/planilhas"),
            Path("dados")
        ],
        description="Diretórios permitidos para upload"
    )
    
    @validator("ALLOWED_UPLOAD_DIRS", pre=True)
    def parse_upload_dirs(cls, v):
        """Parse diretórios de upload"""
        if isinstance(v, str):
            return [Path(d.strip()) for d in v.split(",")]
        return v
    
    # ==================== VALIDAÇÃO ====================
    
    @validator("SECRET_KEY")
    def validate_secret_key(cls, v, values):
        """Valida SECRET_KEY em produção"""
        if values.get("ENVIRONMENT") == "production" and v == "CHANGE_THIS_IN_PRODUCTION":
            raise ValueError("SECRET_KEY deve ser alterado em produção!")
        return v
    
    @validator("ALLOWED_ORIGINS")
    def validate_cors_production(cls, v, values):
        """Valida CORS em produção"""
        if values.get("ENVIRONMENT") == "production":
            if "*" in v or "localhost" in str(v):
                raise ValueError("CORS não pode conter '*' ou 'localhost' em produção!")
        return v
    
    # ==================== MÉTODOS ====================
    
    def get_root_dir(self) -> Path:
        """Retorna diretório raiz do projeto"""
        return Path(__file__).resolve().parents[2]
    
    def get_absolute_path(self, relative_path: Path) -> Path:
        """Converte caminho relativo para absoluto"""
        if relative_path.is_absolute():
            return relative_path
        return self.get_root_dir() / relative_path
    
    class Config:
        """Configuração do Pydantic"""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Instância global de configuração
settings = Settings()


def get_settings() -> Settings:
    """
    Retorna instância de configuração
    
    Útil para dependency injection no FastAPI
    """
    return settings


def reload_settings():
    """Recarrega configurações do .env"""
    global settings
    settings = Settings()
    return settings
