"""
Pipeline de Consolidação - Orquestra todo o processo de unificação

Fluxo completo:
1. Lê CSVs de múltiplos fornecedores
2. Consolida em schema unificado
3. Gera embeddings (texto + imagem)
4. Categoriza automaticamente (Shopee + ML)
5. Indexa em database vetorial
6. Exporta resultados
"""

import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.services.consolidador_fornecedores import ConsolidadorFornecedores
from modulo03_inteligencia_marketplace.services.categorizador_ml import (
    CategorizadorML,
    ModeloSentenceTransformer,
    ModeloCLIP
)
from modulo03_inteligencia_marketplace.adapters.database.database_vetorial import DatabaseVetorial
from modulo03_inteligencia_marketplace.core.produto_unificado import ProdutoUnificado


class PipelineConsolidacao:
    """
    Pipeline completo de consolidação de fornecedores

    Uso recomendado (caminhos padrão do projeto):
        pipeline = PipelineConsolidacao.criar_com_caminhos_padrao()
        pipeline.processar_fornecedores([
            (ROOT_DIR / "modulo02_motor_de_busca/dados/planilhas/emilar/fornecedor_emilar.csv", "emilar"),
            (ROOT_DIR / "modulo02_motor_de_busca/dados/planilhas/clink/fornecedor_clink.csv", "clink"),
        ])
        pipeline.exportar_resultados(ROOT_DIR / "dados/produtos_unificados.json")

    Uso manual (caminhos explícitos):
        pipeline = PipelineConsolidacao(
            caminho_categorias_shopee=ROOT_DIR / "dados/categorias/shopee_categorias_COMPLETO.json",
            caminho_categorias_ml=ROOT_DIR / "dados/categorias/ml_categorias_completo.json",
            caminho_db_vetorial=ROOT_DIR / "dados/database_vetorial",
        )
    """

    @classmethod
    def criar_com_caminhos_padrao(cls, usar_clip: bool = False) -> "PipelineConsolidacao":
        """Cria pipeline usando os caminhos padrão do projeto."""
        return cls(
            caminho_categorias_shopee=ROOT_DIR / "dados" / "categorias" / "shopee_categorias_COMPLETO.json",
            caminho_categorias_ml=ROOT_DIR / "dados" / "categorias" / "ml_categorias_completo.json",
            caminho_db_vetorial=ROOT_DIR / "dados" / "database_vetorial",
            usar_clip=usar_clip,
        )
    
    def __init__(self,
                 caminho_categorias_shopee: Path,
                 caminho_categorias_ml: Path,
                 caminho_db_vetorial: Path,
                 usar_clip: bool = False):
        """
        Inicializa pipeline
        
        Args:
            caminho_categorias_shopee: JSON com categorias Shopee
            caminho_categorias_ml: JSON com categorias Mercado Livre
            caminho_db_vetorial: Diretório para ChromaDB
            usar_clip: Se True, usa CLIP para imagens (requer GPU/CPU potente)
        """
        print("=" * 80)
        print("INICIALIZANDO PIPELINE DE CONSOLIDAÇÃO")
        print("=" * 80)
        
        # Componentes
        self.consolidador = ConsolidadorFornecedores()
        
        print("\n[1/3] Carregando modelos de ML...")
        self.categorizador = CategorizadorML(
            caminho_categorias_shopee=Path(caminho_categorias_shopee),
            caminho_categorias_ml=Path(caminho_categorias_ml),
            usar_clip=usar_clip
        )
        
        print("\n[2/3] Inicializando database vetorial...")
        self.db_vetorial = DatabaseVetorial(caminho_db=Path(caminho_db_vetorial))
        
        print("\n[3/3] Pipeline pronto!")
        print("=" * 80)
        
        # Estatísticas
        self.stats = {
            'inicio': datetime.now(),
            'fornecedores_processados': 0,
            'produtos_consolidados': 0,
            'produtos_categorizados': 0,
            'produtos_indexados': 0,
            'tempo_total_segundos': 0,
            'erros': []
        }
    
    def processar_fornecedores(self,
                              arquivos: List[tuple],
                              categorizar: bool = True,
                              indexar: bool = True,
                              usar_imagem_categorizacao: bool = False) -> Dict[str, Any]:
        """
        Processa múltiplos fornecedores
        
        Args:
            arquivos: Lista de tuplas (caminho_csv, nome_fornecedor)
            categorizar: Se True, categoriza produtos automaticamente
            indexar: Se True, indexa em database vetorial
            usar_imagem_categorizacao: Se True, usa CLIP na categorização
        
        Returns:
            Estatísticas do processamento
        """
        inicio = time.time()
        
        # Etapa 1: Consolidação
        print("\n" + "=" * 80)
        print("ETAPA 1: CONSOLIDAÇÃO DE FORNECEDORES")
        print("=" * 80)
        
        stats_consolidacao = self.consolidador.processar_multiplos_csvs(arquivos)
        self.stats['fornecedores_processados'] = len(arquivos)
        self.stats['produtos_consolidados'] = stats_consolidacao['total_processados']
        
        print(f"\n✓ Consolidados {stats_consolidacao['total_processados']} produtos")
        print(f"  Por fornecedor: {stats_consolidacao['por_fornecedor']}")
        if stats_consolidacao['total_erros'] > 0:
            print(f"  ⚠ {stats_consolidacao['total_erros']} erros encontrados")
        
        # Etapa 2: Categorização (opcional)
        if categorizar and self.consolidador.produtos_unificados:
            print("\n" + "=" * 80)
            print("ETAPA 2: CATEGORIZAÇÃO AUTOMÁTICA (ML)")
            print("=" * 80)
            
            stats_cat = self.categorizador.categorizar_lote(
                produtos=self.consolidador.produtos_unificados,
                usar_imagem=usar_imagem_categorizacao,
                mostrar_progresso=True
            )
            
            self.stats['produtos_categorizados'] = stats_cat['categorizados']
            
            print(f"\n✓ Categorizados {stats_cat['categorizados']} produtos")
            print(f"  Taxa de sucesso: {stats_cat['taxa_sucesso']:.1f}%")
            print(f"  Requerem revisão: {stats_cat['requerem_revisao']} ({stats_cat['taxa_revisao']:.1f}%)")
        
        # Etapa 3: Indexação vetorial (opcional)
        if indexar and self.consolidador.produtos_unificados:
            print("\n" + "=" * 80)
            print("ETAPA 3: INDEXAÇÃO VETORIAL (ChromaDB)")
            print("=" * 80)
            
            self.db_vetorial.adicionar_produtos_lote(
                produtos=self.consolidador.produtos_unificados,
                batch_size=100
            )
            
            self.stats['produtos_indexados'] = len(self.consolidador.produtos_unificados)
            
            stats_db = self.db_vetorial.obter_estatisticas()
            print(f"\n✓ Indexados {stats_db['total_produtos_texto']} produtos")
            print(f"  Com embeddings de imagem: {stats_db['total_produtos_imagem']}")
            print(f"  Cobertura de imagem: {stats_db['cobertura_imagem_pct']:.1f}%")
        
        # Finalização
        tempo_total = time.time() - inicio
        self.stats['tempo_total_segundos'] = tempo_total
        self.stats['fim'] = datetime.now()
        
        print("\n" + "=" * 80)
        print("PIPELINE CONCLUÍDO")
        print("=" * 80)
        print(f"Tempo total: {tempo_total:.1f}s ({tempo_total/60:.1f} min)")
        print(f"Produtos/segundo: {self.stats['produtos_consolidados']/tempo_total:.1f}")
        
        return self.stats
    
    def exportar_resultados(self,
                           caminho_json: Optional[Path] = None,
                           caminho_csv: Optional[Path] = None):
        """
        Exporta resultados consolidados
        
        Args:
            caminho_json: Caminho para exportar JSON completo
            caminho_csv: Caminho para exportar CSV simplificado
        """
        print("\n" + "=" * 80)
        print("EXPORTANDO RESULTADOS")
        print("=" * 80)
        
        if caminho_json:
            self.consolidador.exportar_json(Path(caminho_json))
            print(f"✓ JSON exportado: {caminho_json}")
        
        if caminho_csv:
            self.consolidador.exportar_csv_unificado(Path(caminho_csv))
            print(f"✓ CSV exportado: {caminho_csv}")
        
        # Exporta estatísticas
        caminho_stats = Path(caminho_json).parent / "estatisticas_consolidacao.json" if caminho_json else None
        if caminho_stats:
            stats_completas = {
                **self.stats,
                'estatisticas_produtos': self.consolidador.obter_estatisticas(),
                'estatisticas_db': self.db_vetorial.obter_estatisticas()
            }
            
            # Converte datetime para string
            stats_completas['inicio'] = stats_completas['inicio'].isoformat()
            stats_completas['fim'] = stats_completas['fim'].isoformat()
            
            with open(caminho_stats, 'w', encoding='utf-8') as f:
                json.dump(stats_completas, f, ensure_ascii=False, indent=2)
            
            print(f"✓ Estatísticas exportadas: {caminho_stats}")
    
    def buscar_produto(self, query: str, n_resultados: int = 10) -> List[Dict[str, Any]]:
        """
        Busca produtos por texto natural
        
        Args:
            query: Texto de busca (ex: "garrafa térmica azul")
            n_resultados: Número de resultados
        
        Returns:
            Lista de produtos similares
        """
        return self.db_vetorial.buscar_por_texto(
            query_texto=query,
            modelo_embedding=self.categorizador.modelo_texto,
            n_resultados=n_resultados
        )
    
    def obter_produto_por_id(self, id_interno: str) -> Optional[ProdutoUnificado]:
        """Retorna produto pelo ID interno"""
        for produto in self.consolidador.produtos_unificados:
            if produto.id_interno == id_interno:
                return produto
        return None
    
    def gerar_relatorio(self) -> str:
        """Gera relatório textual do processamento"""
        stats_produtos = self.consolidador.obter_estatisticas()
        
        relatorio = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    RELATÓRIO DE CONSOLIDAÇÃO DE FORNECEDORES                 ║
╚══════════════════════════════════════════════════════════════════════════════╝

📊 RESUMO GERAL
─────────────────────────────────────────────────────────────────────────────
  • Fornecedores processados: {self.stats['fornecedores_processados']}
  • Produtos consolidados: {self.stats['produtos_consolidados']}
  • Produtos categorizados: {self.stats['produtos_categorizados']}
  • Produtos indexados: {self.stats['produtos_indexados']}
  • Tempo total: {self.stats['tempo_total_segundos']:.1f}s

📦 ESTATÍSTICAS DE PRODUTOS
─────────────────────────────────────────────────────────────────────────────
  • Total de produtos: {stats_produtos.get('total_produtos', 0)}
  • Com código EAN: {stats_produtos.get('com_ean', 0)}
  • Com imagem: {stats_produtos.get('com_imagem', 0)}
  • Com dimensões: {stats_produtos.get('com_dimensoes', 0)}
  
  • Preço médio: R$ {stats_produtos.get('preco_medio', 0):.2f}
  • Preço mínimo: R$ {stats_produtos.get('preco_minimo', 0):.2f}
  • Preço máximo: R$ {stats_produtos.get('preco_maximo', 0):.2f}

🏪 POR FORNECEDOR
─────────────────────────────────────────────────────────────────────────────
"""
        
        for fornecedor, qtd in stats_produtos.get('por_fornecedor', {}).items():
            relatorio += f"  • {fornecedor}: {qtd} produtos\n"
        
        relatorio += f"""
⚠️  ERROS E AVISOS
─────────────────────────────────────────────────────────────────────────────
  • Total de erros: {len(self.consolidador.erros)}
"""
        
        if self.consolidador.erros:
            relatorio += "\n  Primeiros 5 erros:\n"
            for erro in self.consolidador.erros[:5]:
                relatorio += f"    - Linha {erro.get('linha', '?')}: {erro.get('erro', 'Erro desconhecido')}\n"
        
        relatorio += "\n" + "═" * 80 + "\n"
        
        return relatorio


class PipelineIncrementalHorario:
    """
    Pipeline para atualização incremental (executado a cada hora)
    
    Detecta mudanças nos CSVs e atualiza apenas produtos novos/modificados
    """
    
    def __init__(self, pipeline: PipelineConsolidacao, caminho_cache: Path):
        """
        Args:
            pipeline: Instância do pipeline principal
            caminho_cache: Arquivo JSON para cache de hashes
        """
        self.pipeline = pipeline
        self.caminho_cache = caminho_cache
        self.cache_hashes = self._carregar_cache()
    
    def _carregar_cache(self) -> Dict[str, str]:
        """Carrega cache de hashes de arquivos"""
        if self.caminho_cache.exists():
            with open(self.caminho_cache, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def _salvar_cache(self):
        """Salva cache de hashes"""
        self.caminho_cache.parent.mkdir(parents=True, exist_ok=True)
        with open(self.caminho_cache, 'w', encoding='utf-8') as f:
            json.dump(self.cache_hashes, f, ensure_ascii=False, indent=2)
    
    def _calcular_hash_arquivo(self, caminho: Path) -> str:
        """Calcula hash MD5 de arquivo"""
        import hashlib
        
        hash_md5 = hashlib.md5()
        with open(caminho, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def processar_incremental(self, arquivos: List[tuple]) -> Dict[str, Any]:
        """
        Processa apenas arquivos modificados
        
        Args:
            arquivos: Lista de tuplas (caminho_csv, nome_fornecedor)
        
        Returns:
            Estatísticas do processamento incremental
        """
        arquivos_modificados = []
        
        print("\n" + "=" * 80)
        print("VERIFICANDO ARQUIVOS MODIFICADOS")
        print("=" * 80)
        
        for caminho, fornecedor in arquivos:
            caminho_path = Path(caminho)
            hash_atual = self._calcular_hash_arquivo(caminho_path)
            hash_cache = self.cache_hashes.get(str(caminho_path))
            
            if hash_atual != hash_cache:
                print(f"✓ Modificado: {caminho_path.name} ({fornecedor})")
                arquivos_modificados.append((caminho, fornecedor))
                self.cache_hashes[str(caminho_path)] = hash_atual
            else:
                print(f"  Sem mudanças: {caminho_path.name}")
        
        if not arquivos_modificados:
            print("\n✓ Nenhum arquivo modificado. Nada a processar.")
            return {'arquivos_processados': 0}
        
        # Processa apenas arquivos modificados
        stats = self.pipeline.processar_fornecedores(
            arquivos=arquivos_modificados,
            categorizar=True,
            indexar=True
        )
        
        # Salva cache atualizado
        self._salvar_cache()
        
        return stats
