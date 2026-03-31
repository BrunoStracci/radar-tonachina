"""
Sistema de Arbitragem Tática Multimodal - CLI Principal
Ponto de entrada para análise de oportunidades de arbitragem
"""

import argparse
import csv
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import List

# Adiciona diretório raiz ao path
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.config.settings import Settings
from modulo03_inteligencia_marketplace.adapters.fornecedores.adapter_clink import AdapterClink
from modulo03_inteligencia_marketplace.adapters.fornecedores.adapter_zeinimport import AdapterZeinimport
from modulo03_inteligencia_marketplace.adapters.fornecedores.adapter_emilar import AdapterEmilar
from modulo03_inteligencia_marketplace.adapters.api_clients.shopee_api import ShopeeAPIClient
from modulo03_inteligencia_marketplace.adapters.database import DatabaseManager
from modulo03_inteligencia_marketplace.services.pareador_produtos import PareadorProdutos
from modulo03_inteligencia_marketplace.core.calculadora_margem import CalculadoraMargem
from modulo03_inteligencia_marketplace.core.classificadores import ClassificadorProdutos
from modulo03_inteligencia_marketplace.core.entidades import (
    Oportunidade, ProdutoMarketplace, RelatorioArbitragem
)


def main():
    """Função principal do CLI"""
    
    parser = argparse.ArgumentParser(
        description="Sistema de Arbitragem Tática Multimodal",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  # Análise básica com Clink e Shopee
  python main_arbitragem.py --fornecedor clink --marketplace shopee
  
  # Com margem mínima customizada
  python main_arbitragem.py --margem-minima 0.18
  
  # Exportar para arquivo específico
  python main_arbitragem.py --output relatorio_2026-03-30.csv
  
  # Modo debug
  python main_arbitragem.py --debug
        """
    )
    
    parser.add_argument(
        "--fornecedor",
        choices=["clink", "zeinimport", "emilar"],
        default="clink",
        help="Fornecedor a analisar (padrão: clink)"
    )
    
    parser.add_argument(
        "--marketplace",
        choices=["shopee", "ml"],
        default="shopee",
        help="Marketplace alvo (padrão: shopee)"
    )
    
    parser.add_argument(
        "--margem-minima",
        type=float,
        default=None,
        help="Margem mínima em decimal (ex: 0.15 = 15%%)"
    )
    
    parser.add_argument(
        "--output",
        default=None,
        help="Arquivo de saída CSV (padrão: oportunidades_YYYY-MM-DD.csv)"
    )
    
    parser.add_argument(
        "--limite",
        type=int,
        default=None,
        help="Limitar análise aos N primeiros produtos"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Modo debug (mais informações)"
    )
    
    parser.add_argument(
        "--status",
        action="store_true",
        help="Exibir status das configurações e sair"
    )
    
    args = parser.parse_args()
    
    # Carrega configurações
    settings = Settings()
    
    # Inicializa banco de dados
    print("🗄️  Inicializando cache...")
    db = DatabaseManager()
    print("✅ Cache pronto")
    print()
    
    # Se --status, exibe e sai
    if args.status:
        settings.exibir_status()
        return
    
    # Cria diretórios necessários
    settings.criar_diretorios()
    
    # Define margem mínima
    margem_minima = args.margem_minima if args.margem_minima else settings.MARGEM_MINIMA_PADRAO
    
    # Define arquivo de saída
    if args.output:
        output_file = args.output
    else:
        data_hoje = datetime.now().strftime("%Y-%m-%d")
        output_file = f"oportunidades_{data_hoje}.csv"
    
    output_path = settings.DIR_RELATORIOS / output_file
    
    # Banner
    print("=" * 70)
    print("🎯 SISTEMA DE ARBITRAGEM TÁTICA MULTIMODAL")
    print("=" * 70)
    print(f"📦 Fornecedor: {args.fornecedor.upper()}")
    print(f"🛒 Marketplace: {args.marketplace.upper()}")
    print(f"💰 Margem mínima: {margem_minima * 100:.1f}%")
    print(f"📄 Arquivo saída: {output_path}")
    print("=" * 70)
    print()
    
    # ETAPA 1: Carrega produtos do fornecedor
    print("📥 [1/5] Carregando produtos do fornecedor...")
    
    if args.fornecedor == "clink":
        if not settings.validar_credenciais_clink():
            print("❌ Credenciais Clink não configuradas no .env")
            print("   Configure CLINK_USER e CLINK_PASS")
            return
        
        adapter_fornecedor = AdapterClink()
        
        # Verifica se CSV existe
        if not adapter_fornecedor.verificar_csv_disponivel():
            print("❌ CSV Clink não encontrado ou vazio")
            print("   Verifique se o arquivo está em: dados/planilhas/fornecedor_clink_*.csv")
            return
        
        # Carrega produtos
        produtos_fornecedor = adapter_fornecedor.listar_produtos(apenas_com_preco=True)
        
        if args.debug:
            stats = adapter_fornecedor.obter_estatisticas()
            print(f"   Total no cache: {stats['total_produtos']}")
            print(f"   Com preço: {stats['produtos_com_preco']}")
            print(f"   Preço médio: R$ {stats['preco_medio']:.2f}")
    
    elif args.fornecedor == "zeinimport":
        adapter_fornecedor = AdapterZeinimport()
        
        # Verifica se CSV existe
        if not adapter_fornecedor.verificar_csv_disponivel():
            print("❌ CSV Zeinimport não encontrado ou vazio")
            print("   Verifique se o arquivo está em: dados/planilhas/zeinimport/fornecedor_zeinimport_*.csv")
            return
        
        # Carrega produtos
        produtos_fornecedor = adapter_fornecedor.listar_produtos(apenas_com_preco=True)
        
        if args.debug:
            stats = adapter_fornecedor.obter_estatisticas()
            print(f"   Total no cache: {stats['total_produtos']}")
            print(f"   Com preço: {stats['produtos_com_preco']}")
            print(f"   Preço médio: R$ {stats['preco_medio']:.2f}")
    
    elif args.fornecedor == "emilar":
        adapter_fornecedor = AdapterEmilar()
        
        # Verifica se CSV existe
        if not adapter_fornecedor.verificar_csv_disponivel():
            print("❌ CSV Emilar não encontrado ou vazio")
            print("   Verifique se o arquivo está em: dados/planilhas/emilar/fornecedor_emilar_*.csv")
            return
        
        # Carrega produtos
        produtos_fornecedor = adapter_fornecedor.listar_produtos(apenas_com_preco=True)
        
        if args.debug:
            stats = adapter_fornecedor.obter_estatisticas()
            print(f"   Total no cache: {stats['total_produtos']}")
            print(f"   Com preço: {stats['produtos_com_preco']}")
            print(f"   Preço médio: R$ {stats['preco_medio']:.2f}")
    
    else:
        print(f"❌ Fornecedor {args.fornecedor} não suportado")
        return
    
    # Limita se solicitado
    if args.limite:
        produtos_fornecedor = produtos_fornecedor[:args.limite]
    
    print(f"✅ {len(produtos_fornecedor)} produtos carregados do fornecedor")
    print()
    
    # ETAPA 2: Conecta ao marketplace (ou simula)
    print("🔌 [2/5] Conectando ao marketplace...")
    
    modo_simulacao = False
    
    if args.marketplace == "shopee":
        if settings.validar_credenciais_shopee():
            try:
                shopee_client = ShopeeAPIClient(
                    partner_id=settings.SHOPEE_PARTNER_ID,
                    partner_key=settings.SHOPEE_PARTNER_KEY,
                    shop_id=settings.SHOPEE_SHOP_ID,
                    access_token=settings.SHOPEE_ACCESS_TOKEN if settings.SHOPEE_ACCESS_TOKEN else None
                )
                
                if shopee_client.testar_conexao():
                    print("✅ Conectado à API Shopee")
                else:
                    print("⚠️  API Shopee indisponível, usando modo simulação")
                    modo_simulacao = True
            except Exception as e:
                print(f"⚠️  Erro na API Shopee: {e}")
                print("   Usando modo simulação")
                modo_simulacao = True
        else:
            print("⚠️  Credenciais Shopee não configuradas")
            print("   Usando modo simulação com preços estimados")
            modo_simulacao = True
    
    else:
        print("❌ Mercado Livre ainda não implementado")
        modo_simulacao = True
    
    print()
    
    # ETAPA 3: Analisa oportunidades
    print("🔍 [3/5] Analisando oportunidades...")
    
    pareador = PareadorProdutos(score_minimo=settings.SCORE_MINIMO_MATCH)
    calculadora = CalculadoraMargem(marketplace=args.marketplace)
    classificador = ClassificadorProdutos()
    
    oportunidades = []
    
    # Define markup baseado no custo e taxa fixa
    # Taxa fixa de R$ 7 impacta mais produtos baratos, então markup deve ser maior
    def calcular_markup(custo):
        if custo < 10:
            return 7.0  # 7x para produtos muito baratos (custo R$ 4-10 = venda R$ 28-70)
        elif custo < 20:
            return 4.5  # 4.5x para produtos baratos (custo R$ 10-20 = venda R$ 45-90)
        elif custo < 50:
            return 3.0  # 3x para produtos médios
        else:
            return 2.3  # 2.3x para produtos caros
    
    if modo_simulacao:
        print("🔄 Modo Simulação: Calculando margens com preços estimados")
        print("   (Preço sugerido = markup sobre custo)")
        print()
    
    for i, prod_fornecedor in enumerate(produtos_fornecedor, 1):
        if args.debug:
            print(f"  [{i}/{len(produtos_fornecedor)}] {prod_fornecedor.titulo[:50]}...", end="\r")
        
        # Verifica se precisa analisar (cache inteligente)
        necessita_analise, motivo = db.verificar_necessidade_analise(
            prod_fornecedor.codigo,
            prod_fornecedor.fornecedor,
            prod_fornecedor.preco_custo,
            dias_validade_cache=1  # Cache de 1 dia
        )
        
        if not necessita_analise:
            if args.debug:
                print(f"  [{i}/{len(produtos_fornecedor)}] {prod_fornecedor.titulo[:50]}... ⏭️  {motivo}")
            continue
        
        # Calcula preço de venda sugerido baseado no markup
        markup = calcular_markup(prod_fornecedor.preco_custo)
        preco_venda_sugerido = prod_fornecedor.preco_custo * markup
        
        # Calcula margem (usando CNPJ como padrão - taxa fixa R$ 5,00)
        margem_liquida = calculadora.calcular_margem_liquida(
            prod_fornecedor.preco_custo,
            preco_venda_sugerido,
            cnpj=True
        )
        
        # Cria produto marketplace (preço estimado, sem dados reais de mercado)
        produto_mp = ProdutoMarketplace(
            item_id="SIM_" + prod_fornecedor.codigo,
            titulo=prod_fornecedor.titulo,
            preco_venda=preco_venda_sugerido,
            vendas_totais=0,
            estoque_disponivel=0,
            marketplace="shopee"
        )

        # Cria oportunidade — score e IT são 0.0 no modo simulação (sem dados reais)
        oportunidade = Oportunidade(
            produto_fornecedor=prod_fornecedor,
            produto_marketplace=produto_mp,
            margem_bruta=calculadora.calcular_margem_bruta(
                prod_fornecedor.preco_custo,
                preco_venda_sugerido
            ),
            margem_liquida=margem_liquida,
            score_confianca=0.0,   # 0 = sem match real com marketplace
            classificacao="Oportunidade",
            indice_tracao=0.0,     # 0 = sem dados de vendas reais
            preco_sugerido=preco_venda_sugerido,
            roi_estimado=margem_liquida * 100
        )
        
        oportunidades.append(oportunidade)
    
    if not args.debug:
        print()
    
    # Filtra apenas oportunidades viáveis (margem >= mínima)
    oportunidades_viaveis = [op for op in oportunidades if op.margem_liquida >= margem_minima]
    
    print(f"✅ {len(oportunidades_viaveis)} oportunidades viáveis encontradas (de {len(oportunidades)} analisados)")
    print(f"   Produtos com margem < {margem_minima*100:.0f}%: {len(oportunidades) - len(oportunidades_viaveis)}")
    print()
    
    # Usa apenas as viáveis para o relatório
    oportunidades = oportunidades_viaveis
    
    # ETAPA 4: Classifica oportunidades
    print("🏷️  [4/5] Classificando oportunidades...")
    
    for op in oportunidades:
        # Classifica
        op.classificacao = classificador.classificar_oportunidade(op)
        
        # Gera observações
        observacoes = classificador.gerar_observacoes(op)
        for obs in observacoes:
            op.adicionar_observacao(obs)
        
        # Salva oportunidade no banco de dados
        db.salvar_oportunidade({
            'codigo_fornecedor': op.produto_fornecedor.codigo,
            'fornecedor': op.produto_fornecedor.fornecedor,
            'item_id_marketplace': op.produto_marketplace.item_id,
            'marketplace': op.produto_marketplace.marketplace,
            'margem_bruta': op.margem_bruta,
            'margem_liquida': op.margem_liquida,
            'score_confianca': op.score_confianca,
            'classificacao': op.classificacao,
            'indice_tracao': op.indice_tracao,
            'preco_sugerido': op.preco_sugerido,
            'roi_estimado': op.roi_estimado,
            'risco_vazamento': op.risco_vazamento,
            'numero_concorrentes': op.numero_concorrentes,
            'observacoes': op.observacoes,
            'viavel': op.eh_viavel(margem_minima)
        })
        
        # Registra preço no histórico
        db.registrar_preco(
            op.produto_fornecedor.codigo,
            op.produto_fornecedor.preco_custo,
            'custo',
            op.produto_fornecedor.fornecedor,
            None
        )
    
    # Estatísticas por classificação
    classificacoes = {}
    for op in oportunidades:
        classificacoes[op.classificacao] = classificacoes.get(op.classificacao, 0) + 1
    
    for classif, qtd in classificacoes.items():
        print(f"   {classif}: {qtd}")
    
    print()
    
    # ETAPA 5: Gera relatório
    print("📄 [5/5] Gerando relatório...")
    
    # Cria relatório
    relatorio = RelatorioArbitragem(
        oportunidades=oportunidades,
        total_produtos_analisados=len(produtos_fornecedor)
    )
    relatorio.calcular_estatisticas()
    
    # Exporta para CSV
    with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        
        # Cabeçalho — coluna MODO indica SIMULACAO ou REAL
        writer.writerow([
            "MODO",
            "Código",
            "Título",
            "Fornecedor",
            "Custo Produto (R$)",
            "Preço Venda (R$)",
            f"Comissão MP ({int(calculadora.TAXAS_SHOPEE.get('comissao', 0.14)*100)}%)",
            "Imposto (5%)",
            "Taxa Fixa (R$)",
            "Embalagem (R$)",
            "Custos Totais (R$)",
            "Receita Líquida (R$)",
            "Lucro Líquido (R$)",
            "Margem Bruta (%)",
            "Margem Líquida (%)",
            "Taxa Total (%)",
            "Classificação",
            "Score Confiança",
            "IT (vendas/dia)",
            "ROI (%)",
            "Investimento Mínimo (R$)",
            "Viável",
            "Observações"
        ])

        modo_label = "SIMULACAO" if modo_simulacao else "REAL"

        # Dados com breakdown completo
        for op in oportunidades:
            relatorio_margem = calculadora.gerar_relatorio_margem(
                op.produto_fornecedor.preco_custo,
                op.preco_sugerido,
                cnpj=True
            )

            score_label = "N/A" if modo_simulacao else f"{op.score_confianca:.0f}"
            it_label = "N/A" if modo_simulacao else f"{op.indice_tracao:.1f}"

            writer.writerow([
                modo_label,
                op.produto_fornecedor.codigo,
                op.produto_fornecedor.titulo,
                op.produto_fornecedor.fornecedor,
                f"{op.produto_fornecedor.preco_custo:.2f}",
                f"{op.preco_sugerido:.2f}",
                f"{relatorio_margem['comissao']:.2f}",
                f"{relatorio_margem['impostos']:.2f}",
                f"{relatorio_margem['taxa_fixa']:.2f}",
                f"{relatorio_margem['embalagem']:.2f}",
                f"{relatorio_margem['custos_totais']:.2f}",
                f"{relatorio_margem['receita_liquida']:.2f}",
                f"{relatorio_margem['lucro_liquido']:.2f}",
                f"{op.margem_bruta * 100:.1f}",
                f"{op.margem_liquida * 100:.1f}",
                f"{relatorio_margem['taxa_total_percentual']:.1f}",
                op.classificacao,
                score_label,
                it_label,
                f"{op.roi_estimado:.1f}",
                f"{op.calcular_investimento_necessario():.2f}",
                "Sim" if relatorio_margem['viavel'] else "Não",
                " | ".join(op.observacoes) if op.observacoes else ""
            ])
    
    print(f"✅ Relatório salvo: {output_path}")
    print()
    
    # Resumo final
    print("=" * 70)
    print("📊 RESUMO DA ANÁLISE")
    print("=" * 70)
    print(f"Produtos analisados: {relatorio.total_produtos_analisados}")
    print(f"Oportunidades encontradas: {relatorio.total_oportunidades_encontradas}")
    print(f"Margem média: {relatorio.margem_media * 100:.1f}%")
    print(f"ROI médio: {relatorio.roi_medio:.1f}%")
    print(f"Investimento total necessário: R$ {relatorio.investimento_total_necessario:.2f}")
    print(f"Lucro potencial total: R$ {relatorio.lucro_potencial_total:.2f}")
    print()
    
    # Top 5 oportunidades
    print("🏆 TOP 5 OPORTUNIDADES (por margem):")
    print("-" * 70)
    top5 = relatorio.top_oportunidades(n=5, criterio="margem")
    for i, op in enumerate(top5, 1):
        print(f"{i}. {op.produto_fornecedor.titulo[:50]}")
        print(f"   Margem: {op.margem_liquida * 100:.1f}% | Lucro: R$ {op.calcular_lucro_total():.2f} | {op.classificacao}")
    
    print()
    print("=" * 70)
    print("✅ Análise concluída com sucesso!")
    print("=" * 70)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Análise interrompida pelo usuário")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Erro fatal: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
