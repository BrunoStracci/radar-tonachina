#!/usr/bin/env python3
"""
EXEMPLO DE USO COMPLETO - Pipeline de Consolidação de Fornecedores

Este script demonstra como usar o sistema completo de consolidação:
1. Consolida dados de múltiplos fornecedores
2. Categoriza automaticamente com ML
3. Indexa em database vetorial
4. Realiza buscas rápidas

Uso:
    python exemplo_uso_completo.py
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.services.pipeline_consolidacao import (
    PipelineConsolidacao,
    PipelineIncrementalHorario
)


def exemplo_basico():
    """Exemplo básico: consolida fornecedores e exporta resultados"""
    
    print("\n" + "🚀 " * 40)
    print("EXEMPLO 1: CONSOLIDAÇÃO BÁSICA")
    print("🚀 " * 40)
    
    # Inicializa pipeline
    pipeline = PipelineConsolidacao(
        caminho_categorias_shopee=ROOT_DIR / "dados" / "shopee_categorias_hierarquia_completa.json",
        caminho_categorias_ml=ROOT_DIR / "dados" / "mercado_livre_categorias_completo.json",
        caminho_db_vetorial=ROOT_DIR / "dados" / "database_vetorial",
        usar_clip=False  # True se tiver GPU e quiser usar CLIP para imagens
    )
    
    # Define arquivos de fornecedores
    arquivos_fornecedores = [
        (
            ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "planilhas" / "emilar" / "fornecedor_emilar_2026-03-30_214915.csv",
            "emilar"
        ),
        # Adicione outros fornecedores aqui:
        # (ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "planilhas" / "clink" / "fornecedor_clink.csv", "clink"),
        # (ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "planilhas" / "zeinimport" / "fornecedor_zeinimport.csv", "zeinimport"),
    ]
    
    # Processa fornecedores
    stats = pipeline.processar_fornecedores(
        arquivos=arquivos_fornecedores,
        categorizar=True,  # Categoriza automaticamente
        indexar=True,      # Indexa em database vetorial
        usar_imagem_categorizacao=False  # True para usar CLIP (mais lento)
    )
    
    # Exporta resultados
    pipeline.exportar_resultados(
        caminho_json=ROOT_DIR / "dados" / "produtos_unificados.json",
        caminho_csv=ROOT_DIR / "dados" / "produtos_unificados.csv"
    )
    
    # Exibe relatório
    print(pipeline.gerar_relatorio())
    
    return pipeline


def exemplo_busca_produtos(pipeline: PipelineConsolidacao):
    """Exemplo: busca de produtos por texto natural"""
    
    print("\n" + "🔍 " * 40)
    print("EXEMPLO 2: BUSCA DE PRODUTOS")
    print("🔍 " * 40)
    
    # Busca por texto natural
    queries = [
        "garrafa térmica",
        "brinquedo infantil",
        "organizador de cozinha",
        "ferramenta elétrica"
    ]
    
    for query in queries:
        print(f"\n📌 Buscando: '{query}'")
        print("-" * 80)
        
        resultados = pipeline.buscar_produto(query, n_resultados=5)
        
        for i, resultado in enumerate(resultados, 1):
            print(f"\n{i}. {resultado['metadados']['titulo'][:60]}...")
            print(f"   Fornecedor: {resultado['metadados']['fornecedor']}")
            print(f"   Preço: R$ {resultado['metadados']['preco']:.2f}")
            print(f"   Similaridade: {resultado['similaridade']:.1f}%")
            print(f"   Categoria Shopee: {resultado['metadados'].get('categoria_shopee', 'N/A')}")
            print(f"   Categoria ML: {resultado['metadados'].get('categoria_ml', 'N/A')}")


def exemplo_matching_marketplace(pipeline: PipelineConsolidacao):
    """Exemplo: matching de produto marketplace com fornecedores"""
    
    print("\n" + "🎯 " * 40)
    print("EXEMPLO 3: MATCHING COM MARKETPLACE")
    print("🎯 " * 40)
    
    # Simula produto encontrado no marketplace
    produto_shopee = {
        'titulo': 'Garrafa Térmica Inox 1 Litro com Tampa Rosca',
        'preco': 45.90,
        'categoria': 'Casa e Construção'
    }
    
    print(f"\n📦 Produto Shopee:")
    print(f"   Título: {produto_shopee['titulo']}")
    print(f"   Preço: R$ {produto_shopee['preco']:.2f}")
    print(f"   Categoria: {produto_shopee['categoria']}")
    
    print(f"\n🔍 Buscando fornecedores similares...")
    
    # Busca produtos similares nos fornecedores
    from modulo03_inteligencia_marketplace.adapters.database.database_vetorial import QueryOptimizer
    
    optimizer = QueryOptimizer(pipeline.db_vetorial)
    
    candidatos = optimizer.buscar_produtos_marketplace(
        query_texto=produto_shopee['titulo'],
        modelo_embedding=pipeline.categorizador.modelo_texto,
        marketplace="shopee",
        preco_max=produto_shopee['preco'] * 0.6,  # Margem mínima de 40%
        n_resultados=10
    )
    
    print(f"\n✓ Encontrados {len(candidatos)} candidatos:")
    print("-" * 80)
    
    for i, candidato in enumerate(candidatos[:5], 1):
        preco_fornecedor = candidato['metadados']['preco']
        margem = ((produto_shopee['preco'] - preco_fornecedor) / produto_shopee['preco']) * 100
        
        print(f"\n{i}. {candidato['metadados']['titulo'][:60]}...")
        print(f"   Fornecedor: {candidato['metadados']['fornecedor']}")
        print(f"   Preço: R$ {preco_fornecedor:.2f}")
        print(f"   Margem: {margem:.1f}%")
        print(f"   Similaridade: {candidato['similaridade']:.1f}%")
        print(f"   Score Final: {(candidato['similaridade'] + margem) / 2:.1f}")


def exemplo_atualizacao_incremental():
    """Exemplo: atualização incremental (executar a cada hora)"""
    
    print("\n" + "⏰ " * 40)
    print("EXEMPLO 4: ATUALIZAÇÃO INCREMENTAL (HORÁRIA)")
    print("⏰ " * 40)
    
    # Inicializa pipeline
    pipeline = PipelineConsolidacao(
        caminho_categorias_shopee=ROOT_DIR / "dados" / "shopee_categorias_hierarquia_completa.json",
        caminho_categorias_ml=ROOT_DIR / "dados" / "mercado_livre_categorias_completo.json",
        caminho_db_vetorial=ROOT_DIR / "dados" / "database_vetorial",
        usar_clip=False
    )
    
    # Inicializa pipeline incremental
    pipeline_incremental = PipelineIncrementalHorario(
        pipeline=pipeline,
        caminho_cache=ROOT_DIR / "dados" / "cache_arquivos.json"
    )
    
    # Define arquivos a monitorar
    arquivos_fornecedores = [
        (
            ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "planilhas" / "emilar" / "fornecedor_emilar_2026-03-30_214915.csv",
            "emilar"
        ),
    ]
    
    # Processa apenas arquivos modificados
    stats = pipeline_incremental.processar_incremental(arquivos_fornecedores)
    
    print(f"\n✓ Atualização incremental concluída")
    print(f"  Arquivos processados: {stats.get('arquivos_processados', 0)}")


def exemplo_analise_produto_especifico(pipeline: PipelineConsolidacao):
    """Exemplo: análise detalhada de um produto específico"""
    
    print("\n" + "🔬 " * 40)
    print("EXEMPLO 5: ANÁLISE DETALHADA DE PRODUTO")
    print("🔬 " * 40)
    
    # Pega primeiro produto como exemplo
    if pipeline.consolidador.produtos_unificados:
        produto = pipeline.consolidador.produtos_unificados[0]
        
        print(f"\n📦 Produto: {produto.titulo}")
        print("-" * 80)
        print(f"ID Interno: {produto.id_interno}")
        print(f"Fornecedor: {produto.fornecedor}")
        print(f"SKU: {produto.codigos.sku_fornecedor}")
        print(f"EAN: {produto.codigos.ean13 or 'N/A'}")
        print(f"Preço: R$ {produto.preco.preco_efetivo():.2f}")
        
        if produto.dimensoes.peso_kg:
            print(f"\nDimensões:")
            print(f"  Peso: {produto.dimensoes.peso_kg} kg")
            if produto.dimensoes.altura_cm:
                print(f"  Altura: {produto.dimensoes.altura_cm} cm")
            if produto.dimensoes.largura_cm:
                print(f"  Largura: {produto.dimensoes.largura_cm} cm")
            if produto.dimensoes.comprimento_cm:
                print(f"  Comprimento: {produto.dimensoes.comprimento_cm} cm")
        
        print(f"\nCategorização:")
        print(f"  Shopee: {produto.categorizacao.categoria_shopee or 'N/A'}")
        print(f"  Score Shopee: {produto.categorizacao.score_shopee or 0:.1f}%")
        print(f"  Mercado Livre: {produto.categorizacao.categoria_ml or 'N/A'}")
        print(f"  Score ML: {produto.categorizacao.score_ml or 0:.1f}%")
        print(f"  Requer revisão: {'Sim' if produto.categorizacao.requer_revisao else 'Não'}")
        
        if produto.embeddings.embedding_mypuf:
            print(f"\nMyPUF: {produto.embeddings.embedding_mypuf}")
        
        # Busca produtos similares
        print(f"\n🔍 Produtos similares:")
        print("-" * 80)
        
        from modulo03_inteligencia_marketplace.adapters.database.database_vetorial import QueryOptimizer
        optimizer = QueryOptimizer(pipeline.db_vetorial)
        
        duplicatas = optimizer.buscar_duplicatas(produto, threshold_similaridade=80.0)
        
        if duplicatas:
            for i, dup in enumerate(duplicatas[:3], 1):
                print(f"\n{i}. {dup['metadados']['titulo'][:60]}...")
                print(f"   Fornecedor: {dup['metadados']['fornecedor']}")
                print(f"   Similaridade: {dup['similaridade']:.1f}%")
        else:
            print("  Nenhum produto similar encontrado")


def exemplo_exportar_para_tiny_erp():
    """Exemplo: exporta produtos para formato compatível com Tiny ERP"""
    
    print("\n" + "📤 " * 40)
    print("EXEMPLO 6: EXPORTAÇÃO PARA TINY ERP")
    print("📤 " * 40)
    
    from modulo03_inteligencia_marketplace.adapters.erp.adapter_tiny import AdapterTiny
    
    # Carrega produtos unificados
    import json
    caminho_produtos = ROOT_DIR / "dados" / "produtos_unificados.json"
    
    if not caminho_produtos.exists():
        print("⚠ Execute primeiro o exemplo_basico() para gerar produtos_unificados.json")
        return
    
    with open(caminho_produtos, 'r', encoding='utf-8') as f:
        produtos_dict = json.load(f)
    
    # Converte para ProdutoUnificado
    from modulo03_inteligencia_marketplace.core.produto_unificado import ProdutoUnificado
    produtos = [ProdutoUnificado.from_dict(p) for p in produtos_dict[:10]]  # Primeiros 10
    
    # Exporta para Tiny
    adapter = AdapterTiny()
    
    print(f"\n📦 Exportando {len(produtos)} produtos para Tiny ERP...")
    
    for produto in produtos:
        xml_tiny = adapter.produto_para_xml_tiny(produto)
        print(f"\n✓ {produto.titulo[:50]}...")
        print(f"  SKU: {produto.codigos.sku_fornecedor}")
        print(f"  Preço: R$ {produto.preco.preco_efetivo():.2f}")
    
    # Salva XMLs
    caminho_saida = ROOT_DIR / "dados" / "export_tiny"
    caminho_saida.mkdir(exist_ok=True)
    
    for i, produto in enumerate(produtos, 1):
        xml = adapter.produto_para_xml_tiny(produto)
        arquivo_xml = caminho_saida / f"produto_{i:03d}_{produto.codigos.sku_fornecedor}.xml"
        
        with open(arquivo_xml, 'w', encoding='utf-8') as f:
            f.write(xml)
    
    print(f"\n✓ XMLs salvos em: {caminho_saida}")


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║           SISTEMA DE CONSOLIDAÇÃO DE FORNECEDORES - EXEMPLOS DE USO         ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """)
    
    # Executa exemplos
    try:
        # Exemplo 1: Consolidação básica
        pipeline = exemplo_basico()
        
        # Exemplo 2: Busca de produtos
        exemplo_busca_produtos(pipeline)
        
        # Exemplo 3: Matching com marketplace
        exemplo_matching_marketplace(pipeline)
        
        # Exemplo 4: Atualização incremental
        # exemplo_atualizacao_incremental()  # Descomente para testar
        
        # Exemplo 5: Análise detalhada
        exemplo_analise_produto_especifico(pipeline)
        
        # Exemplo 6: Exportação para Tiny ERP
        # exemplo_exportar_para_tiny_erp()  # Descomente para testar
        
        print("\n" + "✅ " * 40)
        print("TODOS OS EXEMPLOS CONCLUÍDOS COM SUCESSO!")
        print("✅ " * 40)
        
    except Exception as e:
        print(f"\n❌ Erro durante execução: {e}")
        import traceback
        traceback.print_exc()
