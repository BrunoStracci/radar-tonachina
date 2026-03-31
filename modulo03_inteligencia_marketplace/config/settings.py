"""
Configurações do Sistema
Carrega variáveis de ambiente e configurações globais
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Carrega variáveis do arquivo .env
ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)


class Settings:
    """
    Configurações centralizadas do sistema
    
    Carrega credenciais e configurações de:
    - APIs de marketplaces (Shopee, Mercado Livre)
    - Fornecedores (Clink, Zeinimport)
    - Banco de dados
    - Parâmetros de negócio
    """
    
    # ========== SHOPEE API ==========
    SHOPEE_PARTNER_ID: int = int(os.getenv("SHOPEE_PARTNER_ID", "0"))
    SHOPEE_PARTNER_KEY: str = os.getenv("SHOPEE_PARTNER_KEY", "")
    SHOPEE_SHOP_ID: int = int(os.getenv("SHOPEE_SHOP_ID", "0"))
    SHOPEE_ACCESS_TOKEN: str = os.getenv("SHOPEE_ACCESS_TOKEN", "")
    
    # ========== MERCADO LIVRE API ==========
    ML_CLIENT_ID: str = os.getenv("ML_CLIENT_ID", "")
    ML_CLIENT_SECRET: str = os.getenv("ML_CLIENT_SECRET", "")
    ML_ACCESS_TOKEN: str = os.getenv("ML_ACCESS_TOKEN", "")
    ML_REFRESH_TOKEN: str = os.getenv("ML_REFRESH_TOKEN", "")
    
    # ========== FORNECEDORES ==========
    CLINK_USER: str = os.getenv("CLINK_USER", "")
    CLINK_PASS: str = os.getenv("CLINK_PASS", "")
    
    ZEINIMPORT_USER: str = os.getenv("ZEINIMPORT_USER", "")
    ZEINIMPORT_PASS: str = os.getenv("ZEINIMPORT_PASS", "")
    
    # ========== BANCO DE DADOS ==========
    DB_PATH: str = os.getenv("DB_PATH", str(ROOT_DIR / "sistema_arbitragem.db"))
    CACHE_CLINK_PATH: str = os.getenv(
        "CACHE_CLINK_PATH",
        str(ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "cache" / "cache_clink.db")
    )
    CACHE_ZEINIMPORT_PATH: str = os.getenv(
        "CACHE_ZEINIMPORT_PATH",
        str(ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "cache" / "cache_zeinimport.db")
    )
    
    # ========== PARÂMETROS DE NEGÓCIO ==========
    MARGEM_MINIMA_PADRAO: float = float(os.getenv("MARGEM_MINIMA_PADRAO", "0.12"))  # 12%
    MARGEM_IDEAL: float = float(os.getenv("MARGEM_IDEAL", "0.18"))  # 18%
    
    # Classificadores
    ESTRELA_IT_MINIMO: float = float(os.getenv("ESTRELA_IT_MINIMO", "5.0"))
    BASE_DIAS_MINIMO: int = int(os.getenv("BASE_DIAS_MINIMO", "120"))
    BASE_MARGEM_MINIMA: float = float(os.getenv("BASE_MARGEM_MINIMA", "0.15"))
    
    # Pareamento
    SCORE_MINIMO_MATCH: float = float(os.getenv("SCORE_MINIMO_MATCH", "70.0"))
    SCORE_MINIMO_CONFIAVEL: float = float(os.getenv("SCORE_MINIMO_CONFIAVEL", "85.0"))
    
    # ========== DIRETÓRIOS ==========
    DIR_PLANILHAS: Path = ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "planilhas"
    DIR_LOGS: Path = ROOT_DIR / "logs_do_robo"
    DIR_RELATORIOS: Path = ROOT_DIR / "relatorios"
    DIR_CATEGORIAS: Path = ROOT_DIR / "dados" / "categorias"
    
    # ========== OUTROS ==========
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    @classmethod
    def validar_credenciais_shopee(cls) -> bool:
        """Verifica se credenciais Shopee estão configuradas"""
        return all([
            cls.SHOPEE_PARTNER_ID > 0,
            cls.SHOPEE_PARTNER_KEY,
            cls.SHOPEE_SHOP_ID > 0
        ])
    
    @classmethod
    def validar_credenciais_clink(cls) -> bool:
        """Verifica se credenciais Clink estão configuradas"""
        return all([cls.CLINK_USER, cls.CLINK_PASS])
    
    @classmethod
    def criar_diretorios(cls):
        """Cria diretórios necessários se não existirem"""
        cls.DIR_PLANILHAS.mkdir(exist_ok=True)
        cls.DIR_LOGS.mkdir(exist_ok=True)
        cls.DIR_RELATORIOS.mkdir(exist_ok=True)
    
    @classmethod
    def exibir_status(cls):
        """Exibe status das configurações"""
        print("=" * 60)
        print("📋 STATUS DAS CONFIGURAÇÕES")
        print("=" * 60)
        
        print("\n🔌 APIs:")
        print(f"  Shopee: {'✅ Configurada' if cls.validar_credenciais_shopee() else '❌ Não configurada'}")
        print(f"  Mercado Livre: {'✅ Configurada' if cls.ML_CLIENT_ID else '❌ Não configurada'}")
        
        print("\n📦 Fornecedores:")
        print(f"  Clink: {'✅ Configurado' if cls.validar_credenciais_clink() else '❌ Não configurado'}")
        print(f"  Zeinimport: {'✅ Configurado' if cls.ZEINIMPORT_USER else '❌ Não configurado'}")
        
        print("\n💰 Parâmetros de Negócio:")
        print(f"  Margem mínima: {cls.MARGEM_MINIMA_PADRAO * 100:.1f}%")
        print(f"  Margem ideal: {cls.MARGEM_IDEAL * 100:.1f}%")
        print(f"  Score mínimo match: {cls.SCORE_MINIMO_MATCH:.0f}")
        
        print("\n📁 Diretórios:")
        print(f"  Planilhas: {cls.DIR_PLANILHAS}")
        print(f"  Logs: {cls.DIR_LOGS}")
        print(f"  Relatórios: {cls.DIR_RELATORIOS}")
        
        print("\n" + "=" * 60)


# Cria instância global
settings = Settings()
