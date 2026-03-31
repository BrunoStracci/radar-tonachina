from dataclasses import dataclass

@dataclass(frozen=True)
class PoliticasAPI:
    """Configurações de proteção, limites (Rate Limits) e retentativas para evitar bloqueios."""
    
    # --- TINY ERP (O mais restrito - Evitar Erro 429) ---
    TINY_MAX_REQ_POR_SEGUNDO: int = 2
    TINY_TEMPO_ESPERA_ENTRE_REQ_SEGUNDOS: float = 0.6  # Margem de segurança (Conta-gotas)
    
    # --- MERCADO LIVRE ---
    ML_MAX_REQ_POR_SEGUNDO: int = 40       # Limite global é 50, usamos 40 por segurança
    ML_TEMPO_EXPIRACAO_TOKEN_HORAS: int = 6 # Tempo de vida do Access Token
    
    # --- SHOPEE (Open Platform) ---
    SHOPEE_MAX_CHAMADAS_DIARIAS: int = 1000 # Cota inicial do App
    SHOPEE_EXIGE_ASSINATURA_HMAC: bool = True
    
    # --- OLIST ---
    OLIST_MAX_REQ_POR_MINUTO: int = 100
    
    # --- REGRAS GERAIS DE RESILIÊNCIA (Exponential Backoff) ---
    MAX_TENTATIVAS_FALHA: int = 3
    ESPERA_BASE_FALHA_SEGUNDOS: int = 2     # Se der erro, espera 2s, depois 4s, depois 8s...
    TIMEOUT_PADRAO_REQUISICAO: int = 15     # Se o site demorar mais de 15s para responder, aborta.

# Instância pronta para uso
regras_api = PoliticasAPI()
