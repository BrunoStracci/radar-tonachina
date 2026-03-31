import os
from dotenv import load_dotenv

load_dotenv()

class Senhas:
    """Cofre central que lê as variáveis de ambiente e distribui para o sistema."""
    
    # --- CLINK IMPORT ---
    CLINK_USER = os.getenv("CLINK_USER")
    CLINK_PASS = os.getenv("CLINK_PASS")

    # --- MERCADO LIVRE ---
    ML_APP_ID = os.getenv("ML_APP_ID")
    ML_SECRET_KEY = os.getenv("ML_SECRET_KEY")
    ML_REFRESH_TOKEN = os.getenv("ML_REFRESH_TOKEN")
    
    # --- SHOPEE ---
    SHOPEE_PARTNER_ID = os.getenv("SHOPEE_PARTNER_ID")
    SHOPEE_PARTNER_KEY = os.getenv("SHOPEE_PARTNER_KEY")
    SHOPEE_SHOP_ID = os.getenv("SHOPEE_SHOP_ID")
    SHOPEE_BASE_URL = os.getenv("SHOPEE_BASE_URL", "https://partner.shopeemobile.com")
    SHOPEE_REDIRECT_URL = os.getenv("SHOPEE_REDIRECT_URL", "https://localhost:8000/callback")
    
    # --- KWAI SHOP ---
    KWAI_APP_KEY = os.getenv("KWAI_APP_KEY")
    KWAI_APP_SECRET = os.getenv("KWAI_APP_SECRET")
    KWAI_ACCESS_TOKEN = os.getenv("KWAI_ACCESS_TOKEN")
    
    # --- ZEIN IMPORT ---
    ZEIN_USER = os.getenv("ZEIN_USER")
    ZEIN_PASS = os.getenv("ZEIN_PASS")

    # --- UTIMIX ---
    UTIMIX_USER = os.getenv("UTIMIX_USER", "tonachina.marketplaces@gmail.com")
    UTIMIX_PASS = os.getenv("UTIMIX_PASS", "Restrito#66")

    # --- TINY ERP ---
    TINY_API_TOKEN = os.getenv("TINY_API_TOKEN")
    TINY_INTEGRADOR_ID = os.getenv("TINY_INTEGRADOR_ID", "10324")
    TINY_AMBIENTE = os.getenv("TINY_AMBIENTE", "producao")

    # --- OLIST ---
    OLIST_API_KEY = os.getenv("OLIST_API_KEY")

    @classmethod
    def verificar_chaves_vitais(cls, contexto="Geral"):
        """Verifica se as chaves essenciais daquele ecossistema estão presentes."""
        faltando = []
        
        if contexto in ["Geral", "MercadoLivre"]:
            if not cls.ML_APP_ID: faltando.append("ML_APP_ID")
            if not cls.ML_SECRET_KEY: faltando.append("ML_SECRET_KEY")
            
        if contexto in ["Geral", "Clink"]:
            if not cls.CLINK_USER: faltando.append("CLINK_USER")
            if not cls.CLINK_PASS: faltando.append("CLINK_PASS")
            
        if contexto in ["Geral", "Shopee"]:
            if not cls.SHOPEE_PARTNER_ID: faltando.append("SHOPEE_PARTNER_ID")
            if not cls.SHOPEE_PARTNER_KEY: faltando.append("SHOPEE_PARTNER_KEY")
            if not cls.SHOPEE_SHOP_ID: faltando.append("SHOPEE_SHOP_ID")
            
        if contexto in ["Geral", "Tiny"]:
            if not cls.TINY_API_TOKEN: faltando.append("TINY_API_TOKEN")
            if not cls.TINY_INTEGRADOR_ID: faltando.append("TINY_INTEGRADOR_ID")
            
        if faltando:
            print(f"[ERRO - {contexto}] Faltam estas chaves no arquivo .env: {', '.join(faltando)}")
            return False
        return True
