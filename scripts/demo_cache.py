"""Script de demonstração do coletor Clink v2 com cache SQLite.

Demonstra:
1. Estatísticas do cache
2. Consulta offline (sem navegador)
3. Coleta com cache (incremental)
4. Coleta forçada (ignora cache)
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, '.')

from modulo02_motor_de_busca.coletor_clink_v2 import criar_coletor_do_env, SQLiteCacheStore


def demo_estatisticas(cache: SQLiteCacheStore):
    """Mostra estatísticas do cache."""
    print("\n" + "="*60)
    print("DEMO 1: ESTATISTICAS DO CACHE")
    print("="*60)
    stats = cache.estatisticas()
    print(f"Total de registros:    {stats['total']}")
    print(f"Produtos ativos:       {stats['ativos']}")
    print(f"Produtos inativos:     {stats['inativos']}")
    print(f"Produtos stale (>24h):   {stats['stale']}")
    print(f"Produtos validos:      {stats['validos']}")
    print(f"TTL configurado:       {stats['ttl_horas']} horas")
    print("="*60)


def demo_consulta_offline(coletor):
    """Demonstra consulta offline (sem abrir navegador)."""
    print("\n" + "="*60)
    print("DEMO 2: CONSULTA OFFLINE (Sem Navegador)")
    print("="*60)
    print("Buscando produtos do cache SQLite...")
    print("-" * 60)
    
    produtos = coletor.consultar_offline(apenas_validos=True)
    
    if produtos:
        print(f"\n✓ {len(produtos)} produtos carregados do cache!")
        print("\nAmostra (primeiros 3):")
        for i, p in enumerate(produtos[:3], 1):
            print(f"  {i}. {p.codigo_produto}: {p.titulo[:40]}...")
            print(f"     Preço: R${p.valor_unitario} | Caixa: R${p.valor_caixa}")
    else:
        print("\n✗ Cache vazio ou todos produtos stale")
        print("   Execute coleta online primeiro!")
    print("="*60)


async def demo_coleta_com_cache(coletor, cache, limite=3):
    """Demonstra coleta incremental com cache."""
    print("\n" + "="*60)
    print("DEMO 3: COLETA INCREMENTAL (Com Cache)")
    print("="*60)
    print(f"Coletando {limite} produtos...")
    print("Produtos em cache serão pulados automaticamente.")
    print("-" * 60)
    
    produtos = await coletor.coletar_todos(limite=limite, headless=False)
    
    if produtos:
        print(f"\n✓ Coleta concluída: {len(produtos)} produtos")
        
        # Mostra estatísticas atualizadas
        stats = cache.estatisticas()
        print(f"\nCache atualizado:")
        print(f"  - Total no cache: {stats['total']}")
        print(f"  - Válidos: {stats['validos']}")
    else:
        print("\n✗ Nenhum produto coletado")
    print("="*60)
    return produtos


def demo_forcar_recolecao():
    """Demonstra coleta forçada (ignora cache)."""
    print("\n" + "="*60)
    print("DEMO 4: FORÇAR RECOLECAO (--force)")
    print("="*60)
    print("Criando coletor com force_recollection=True")
    print("Isso ignora o cache e recolhe tudo do site.")
    print("-" * 60)
    print("Modo de uso:")
    print("  python coletor_clink_v2.py --force --limite 5")
    print("="*60)


async def main():
    print("\n" + "#"*60)
    print("# COLETOR CLINK V2 - DEMONSTRACAO DO CACHE SQLITE")
    print("#"*60)
    
    # Inicializa cache
    ROOT_DIR = Path(__file__).parent.parent
    cache_path = ROOT_DIR / "dados" / "cache" / "cache_clink.db"
    cache = SQLiteCacheStore(cache_path, ttl_horas=24)
    coletor = criar_coletor_do_env(cache=cache)
    
    # DEMO 1: Estatísticas
    demo_estatisticas(cache)
    
    # DEMO 2: Consulta Offline
    demo_consulta_offline(coletor)
    
    # Pergunta se quer executar coleta
    print("\n" + "-"*60)
    resposta = input("Executar coleta online de teste (3 produtos)? [s/N]: ")
    
    if resposta.lower() == 's':
        # DEMO 3: Coleta com Cache
        produtos = await demo_coleta_com_cache(coletor, cache, limite=3)
        
        if produtos:
            # Exporta
            print("\nExportando planilhas...")
            coletor.exportar_planilha_fornecedor()
            coletor.exportar_planilha_consolidada()
            print("✓ Planilhas geradas na pasta 'planilhas/'")
        
        # DEMO 4: Forçar recolecao
        demo_forcar_recolecao()
    else:
        print("\nPulando coleta online.")
    
    # Fecha cache
    cache.close()
    
    print("\n" + "#"*60)
    print("# DEMONSTRACAO CONCLUIDA")
    print("#"*60)
    print("\nComandos uteis:")
    print("  python coletor_clink_v2.py --stats      # Ver estatísticas")
    print("  python coletor_clink_v2.py --offline    # Consultar cache")
    print("  python coletor_clink_v2.py --force        # Recoletar tudo")
    print("  python coletor_clink_v2.py --limite 50   # Coletar 50 produtos")
    print()


if __name__ == "__main__":
    asyncio.run(main())
