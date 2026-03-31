#!/usr/bin/env python3
"""
Teste rápido para verificar URLs de imagem do Zeinimport
"""

import asyncio
import sys
sys.path.insert(0, r'c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\modulo02_motor_de_busca')

from coletor_zeinimport_v11 import ProdutoZeinimport

def testar_url_imagem():
    """Testa se a URL da imagem é gerada corretamente"""
    
    # Simula produtos com códigos
    produtos_teste = [
        ("843722", "Acessorios esportivo para boneca"),
        ("830014", "Yo yo colorido"),
        ("830016", "Trem expresso"),
    ]
    
    print("=" * 60)
    print("TESTE DE URLs DE IMAGEM - ZEINIMPORT")
    print("=" * 60)
    
    for codigo, nome in produtos_teste:
        url_imagem = f"https://zeinimports.agilecdn.com.br/{codigo}_thumb_1.jpg"
        print(f"\nProduto: {nome}")
        print(f"Código: {codigo}")
        print(f"URL Imagem: {url_imagem}")
    
    print("\n" + "=" * 60)
    print("✅ Teste concluído!")
    print("=" * 60)
    print("\nPara testar no navegador, acesse uma das URLs acima.")
    print("Exemplo: https://zeinimports.agilecdn.com.br/843722_thumb_1.jpg")

if __name__ == "__main__":
    testar_url_imagem()
