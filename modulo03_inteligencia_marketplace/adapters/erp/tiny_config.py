"""
Configurações da API Tiny ERP
"""
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


class TinyConfig:
    """Configurações centralizadas para integração com Tiny ERP"""
    
    # Token de API (obrigatório)
    API_TOKEN: str = os.getenv("TINY_API_TOKEN", "")
    
    # Identificador do integrador
    INTEGRADOR_ID: str = os.getenv("TINY_INTEGRADOR_ID", "10324")
    
    # Ambiente: 'producao' ou 'sandbox'
    AMBIENTE: str = os.getenv("TINY_AMBIENTE", "producao")
    
    # Endpoints da API
    BASE_URL_PRODUCAO: str = "https://api.tiny.com.br/api2"
    BASE_URL_SANDBOX: str = "https://api.tiny.com.br/api-sandbox"
    
    # Configurações de NF-e
    SERIE_NFE: str = os.getenv("TINY_SERIE_NFE", "1")
    NATUREZA_OPERACAO: str = os.getenv("TINY_NATUREZA_OPERACAO", "Venda")
    
    # Comportamento
    EMITIR_IMEDIATAMENTE: bool = os.getenv("TINY_EMITIR_IMEDIATAMENTE", "true").lower() == "true"
    
    # Webhook
    WEBHOOK_URL: str = os.getenv("TINY_WEBHOOK_URL", "")
    
    @classmethod
    def get_base_url(cls) -> str:
        """Retorna URL base conforme ambiente"""
        return cls.BASE_URL_PRODUCAO if cls.AMBIENTE == "producao" else cls.BASE_URL_SANDBOX
    
    @classmethod
    def validar_configuracao(cls) -> tuple[bool, list[str]]:
        """Valida se todas as configurações necessárias estão presentes"""
        erros = []
        
        if not cls.API_TOKEN:
            erros.append("TINY_API_TOKEN não configurado no .env")
        
        if not cls.INTEGRADOR_ID:
            erros.append("TINY_INTEGRADOR_ID não configurado")
        
        if cls.AMBIENTE not in ["producao", "sandbox"]:
            erros.append(f"TINY_AMBIENTE inválido: {cls.AMBIENTE}")
        
        return len(erros) == 0, erros
    
    @classmethod
    def exibir_status(cls) -> None:
        """Exibe status das configurações"""
        print("=" * 60)
        print("🔧 CONFIGURAÇÃO TINY ERP")
        print("=" * 60)
        print(f"Ambiente: {cls.AMBIENTE.upper()}")
        print(f"Base URL: {cls.get_base_url()}")
        print(f"Token: {'✅ Configurado' if cls.API_TOKEN else '❌ Ausente'}")
        print(f"Integrador ID: {cls.INTEGRADOR_ID}")
        print(f"Série NF-e: {cls.SERIE_NFE}")
        print(f"Natureza: {cls.NATUREZA_OPERACAO}")
        print(f"Emissão Imediata: {'Sim' if cls.EMITIR_IMEDIATAMENTE else 'Não'}")
        
        valido, erros = cls.validar_configuracao()
        if not valido:
            print("\n❌ Erros encontrados:")
            for erro in erros:
                print(f"   - {erro}")
        else:
            print("\n✅ Configuração válida")
        print("=" * 60)
