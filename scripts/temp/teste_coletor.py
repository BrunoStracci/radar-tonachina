"""Script de teste do coletor Zeinimport v11."""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, '.')

from modulo02_motor_de_busca.coletor_zeinimport_v11 import ColetorZeinimportV11, exportar_csv_do_cache

async def testar():
    coletor = ColetorZeinimportV11()
    print("="*60)
    print("TESTE DE EXTRACAO DIRETA - ZEINIMPORT V11")
    print("="*60)
    print("Iniciando coleta de teste (10 produtos)...")
    
    # Coleta 10 produtos
    produtos = await coletor.coletar(limite=10)
    
    if produtos:
        print(f"\n[OK] Coletados {len(produtos)} produtos")
        
        # Mostra amostra com URLs de imagem
        print("\nAmostra dos dados (com imagens):")
        for p in produtos:
            print(f"  - {p.codigo}: {p.titulo[:40]}...")
            print(f"    Preco: {p.valor} | Imagem: {p.imagem or 'NAO EXTRAIDA'}")
        
        # Salva CSV com timestamp único
        from modulo02_motor_de_busca.coletor_zeinimport_v11 import exportar_csv
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        exportar_csv(produtos, f"_teste_{timestamp}")
    else:
        print("\n[FALHA] Nenhum produto coletado")
    
    return produtos

if __name__ == "__main__":
    produtos = asyncio.run(testar())
