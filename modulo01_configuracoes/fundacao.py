"""Entrada central da Fundação do sistema.

Este módulo reúne as peças-base do projeto em um só lugar para facilitar imports
simples e evitar acoplamento entre módulos futuros.
"""

from .iniciador_do_navegador import iniciar_navegador_com_avantpro
from .logger_do_sistema import log
from .politicas_de_apis_2026 import regras_api
from .senhas_e_acessos import Senhas
from .taxas_e_limites_kwai_2026 import regras_kwai
from .taxas_e_limites_mercado_livre_2026 import regras_ml
from .taxas_e_limites_pdf_2026 import regras_pdf
from .taxas_e_limites_shopee_2026 import regras_shopee


__all__ = [
    "Senhas",
    "regras_ml",
    "regras_shopee",
    "regras_kwai",
    "regras_api",
    "regras_pdf",
    "log",
    "iniciar_navegador_com_avantpro",
]
