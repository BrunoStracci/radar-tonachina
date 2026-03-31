"""
File Watcher - Monitora pastas de fornecedores e atualiza automaticamente

Funcionalidades:
- Monitora pastas de CSVs dos coletores (Emilar, Clink, Zeinimport)
- Detecta novos arquivos ou modificações
- Dispara pipeline de consolidação automaticamente
- Debounce para evitar múltiplas execuções
- Logs detalhados de processamento
"""

import time
import threading
from pathlib import Path
from typing import Dict, List, Callable, Optional, Set
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.services.pipeline_consolidacao import PipelineConsolidacao
from modulo03_inteligencia_marketplace.adapters.database.cache_embeddings import (
    CacheEmbeddings,
    CategorizadorComCache
)


class CSVFileHandler(FileSystemEventHandler):
    """
    Handler para eventos de arquivos CSV
    
    Detecta:
    - Criação de novos arquivos CSV
    - Modificação de arquivos CSV existentes
    - Ignora arquivos temporários
    """
    
    def __init__(self, callback: Callable, debounce_seconds: int = 5):
        """
        Args:
            callback: Função a chamar quando arquivo CSV é criado/modificado
            debounce_seconds: Segundos para aguardar antes de processar (evita múltiplas execuções)
        """
        super().__init__()
        self.callback = callback
        self.debounce_seconds = debounce_seconds
        self.pending_files: Dict[str, float] = {}  # arquivo -> timestamp
        self.lock = threading.Lock()
        
        # Thread para processar arquivos pendentes
        self.processing_thread = threading.Thread(target=self._process_pending_files, daemon=True)
        self.processing_thread.start()
    
    def on_created(self, event: FileSystemEvent):
        """Chamado quando arquivo é criado"""
        if not event.is_directory and event.src_path.endswith('.csv'):
            self._add_pending_file(event.src_path)
    
    def on_modified(self, event: FileSystemEvent):
        """Chamado quando arquivo é modificado"""
        if not event.is_directory and event.src_path.endswith('.csv'):
            self._add_pending_file(event.src_path)
    
    def _add_pending_file(self, filepath: str):
        """Adiciona arquivo à fila de processamento"""
        # Ignora arquivos temporários
        if '~' in filepath or filepath.endswith('.tmp'):
            return
        
        with self.lock:
            self.pending_files[filepath] = time.time()
            print(f"📁 Arquivo detectado: {Path(filepath).name}")
    
    def _process_pending_files(self):
        """Thread que processa arquivos após debounce"""
        while True:
            time.sleep(1)
            
            with self.lock:
                now = time.time()
                files_to_process = []
                
                # Verifica quais arquivos já passaram do debounce
                for filepath, timestamp in list(self.pending_files.items()):
                    if now - timestamp >= self.debounce_seconds:
                        files_to_process.append(filepath)
                        del self.pending_files[filepath]
            
            # Processa arquivos (fora do lock)
            if files_to_process:
                self.callback(files_to_process)


class FileWatcherConsolidacao:
    """
    File Watcher para consolidação automática de fornecedores
    
    Monitora pastas específicas e dispara pipeline quando novos CSVs chegam
    """
    
    def __init__(self,
                 pipeline: PipelineConsolidacao,
                 cache_embeddings: Optional[CacheEmbeddings] = None,
                 debounce_seconds: int = 5):
        """
        Args:
            pipeline: Instância do pipeline de consolidação
            cache_embeddings: Cache de embeddings (opcional)
            debounce_seconds: Segundos para aguardar antes de processar
        """
        self.pipeline = pipeline
        self.cache_embeddings = cache_embeddings
        self.debounce_seconds = debounce_seconds
        
        # Configuração de pastas a monitorar
        self.pastas_monitoradas: Dict[str, str] = {}  # caminho -> fornecedor
        
        # Observer do watchdog
        self.observer = Observer()
        
        # Estatísticas
        self.stats = {
            'total_processamentos': 0,
            'total_arquivos_processados': 0,
            'ultimo_processamento': None,
            'erros': []
        }
    
    def adicionar_pasta(self, caminho: Path, fornecedor: str):
        """
        Adiciona pasta para monitoramento
        
        Args:
            caminho: Caminho da pasta a monitorar
            fornecedor: Nome do fornecedor (emilar, clink, zeinimport)
        """
        if not caminho.exists():
            print(f"⚠️  Pasta não existe: {caminho}")
            return
        
        self.pastas_monitoradas[str(caminho)] = fornecedor
        print(f"✓ Monitorando: {caminho} ({fornecedor})")
    
    def _processar_arquivos(self, arquivos: List[str]):
        """
        Processa lista de arquivos detectados
        
        Args:
            arquivos: Lista de caminhos de arquivos
        """
        print("\n" + "=" * 80)
        print(f"🚀 PROCESSAMENTO AUTOMÁTICO - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        try:
            # Identifica fornecedor de cada arquivo
            arquivos_por_fornecedor = []
            
            for arquivo in arquivos:
                arquivo_path = Path(arquivo)
                
                # Encontra fornecedor pela pasta
                fornecedor = None
                for pasta, forn in self.pastas_monitoradas.items():
                    if str(arquivo_path.parent).startswith(pasta):
                        fornecedor = forn
                        break
                
                if fornecedor:
                    arquivos_por_fornecedor.append((arquivo, fornecedor))
                    print(f"📦 {arquivo_path.name} → {fornecedor}")
            
            if not arquivos_por_fornecedor:
                print("⚠️  Nenhum arquivo válido para processar")
                return
            
            # Processa com pipeline
            if self.cache_embeddings:
                # Usa cache de embeddings
                print("\n💾 Usando cache de embeddings...")
                stats = self._processar_com_cache(arquivos_por_fornecedor)
            else:
                # Processa normalmente
                stats = self.pipeline.processar_fornecedores(
                    arquivos=arquivos_por_fornecedor,
                    categorizar=True,
                    indexar=True
                )
            
            # Exporta resultados
            self.pipeline.exportar_resultados(
                caminho_json=ROOT_DIR / "dados" / "produtos_unificados.json",
                caminho_csv=ROOT_DIR / "dados" / "produtos_unificados.csv"
            )
            
            # Atualiza estatísticas
            self.stats['total_processamentos'] += 1
            self.stats['total_arquivos_processados'] += len(arquivos)
            self.stats['ultimo_processamento'] = datetime.now().isoformat()
            
            print("\n" + "=" * 80)
            print(f"✅ PROCESSAMENTO CONCLUÍDO")
            print(f"   Arquivos: {len(arquivos)}")
            print(f"   Produtos: {stats.get('produtos_consolidados', 0)}")
            print(f"   Tempo: {stats.get('tempo_total_segundos', 0):.1f}s")
            print("=" * 80 + "\n")
            
        except Exception as e:
            erro = f"Erro ao processar arquivos: {e}"
            print(f"\n❌ {erro}")
            self.stats['erros'].append({
                'timestamp': datetime.now().isoformat(),
                'erro': erro,
                'arquivos': arquivos
            })
            
            import traceback
            traceback.print_exc()
    
    def _processar_com_cache(self, arquivos: List[tuple]) -> Dict:
        """Processa usando cache de embeddings"""
        # Consolida
        stats_consolidacao = self.pipeline.consolidador.processar_multiplos_csvs(arquivos)
        
        # Categoriza com cache
        if self.pipeline.consolidador.produtos_unificados:
            categorizador_cache = CategorizadorComCache(
                categorizador_ml=self.pipeline.categorizador,
                cache=self.cache_embeddings
            )
            
            total = len(self.pipeline.consolidador.produtos_unificados)
            categorizados = 0
            
            for idx, produto in enumerate(self.pipeline.consolidador.produtos_unificados, 1):
                if idx % 100 == 0:
                    print(f"Categorizando {idx}/{total}...")
                
                try:
                    categorizador_cache.categorizar_produto_com_cache(produto)
                    categorizados += 1
                except Exception as e:
                    print(f"Erro ao categorizar {produto.id_interno}: {e}")
            
            # Indexa
            self.pipeline.db_vetorial.adicionar_produtos_lote(
                produtos=self.pipeline.consolidador.produtos_unificados,
                batch_size=100
            )
            
            # Estatísticas do cache
            stats_cache = self.cache_embeddings.obter_estatisticas()
            print(f"\n💾 Cache de Embeddings:")
            print(f"   Hits: {stats_cache['cache_hits']}")
            print(f"   Misses: {stats_cache['cache_misses']}")
            print(f"   Taxa de hit: {stats_cache['taxa_hit_pct']:.1f}%")
        
        return stats_consolidacao
    
    def iniciar(self):
        """Inicia monitoramento de arquivos"""
        if not self.pastas_monitoradas:
            print("⚠️  Nenhuma pasta configurada para monitoramento")
            return
        
        print("\n" + "🔍 " * 40)
        print("FILE WATCHER - MONITORAMENTO ATIVO")
        print("🔍 " * 40)
        
        # Cria handler
        handler = CSVFileHandler(
            callback=self._processar_arquivos,
            debounce_seconds=self.debounce_seconds
        )
        
        # Adiciona observadores para cada pasta
        for pasta in self.pastas_monitoradas.keys():
            self.observer.schedule(handler, pasta, recursive=False)
        
        # Inicia observer
        self.observer.start()
        
        print(f"\n✓ Monitorando {len(self.pastas_monitoradas)} pastas")
        print(f"✓ Debounce: {self.debounce_seconds}s")
        print(f"✓ Cache de embeddings: {'Ativo' if self.cache_embeddings else 'Desativado'}")
        print("\n⏳ Aguardando novos arquivos CSV...\n")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n🛑 Encerrando monitoramento...")
            self.parar()
    
    def parar(self):
        """Para monitoramento"""
        self.observer.stop()
        self.observer.join()
        
        if self.cache_embeddings:
            self.cache_embeddings.exportar_estatisticas_diarias()
            self.cache_embeddings.fechar()
        
        print("✓ Monitoramento encerrado")
    
    def obter_estatisticas(self) -> Dict:
        """Retorna estatísticas do file watcher"""
        stats = self.stats.copy()
        
        if self.cache_embeddings:
            stats['cache'] = self.cache_embeddings.obter_estatisticas()
        
        return stats


def criar_file_watcher_padrao() -> FileWatcherConsolidacao:
    """
    Cria file watcher com configuração padrão
    
    Returns:
        FileWatcherConsolidacao configurado
    """
    # Inicializa pipeline
    pipeline = PipelineConsolidacao(
        caminho_categorias_shopee=ROOT_DIR / "dados" / "shopee_categorias_hierarquia_completa.json",
        caminho_categorias_ml=ROOT_DIR / "dados" / "mercado_livre_categorias_completo.json",
        caminho_db_vetorial=ROOT_DIR / "dados" / "database_vetorial",
        usar_clip=False
    )
    
    # Inicializa cache de embeddings
    cache = CacheEmbeddings(
        caminho_db=ROOT_DIR / "dados" / "cache_embeddings.db"
    )
    
    # Cria file watcher
    watcher = FileWatcherConsolidacao(
        pipeline=pipeline,
        cache_embeddings=cache,
        debounce_seconds=5
    )
    
    # Adiciona pastas para monitorar
    pasta_base = ROOT_DIR / "modulo02_motor_de_busca" / "dados" / "planilhas"
    
    watcher.adicionar_pasta(pasta_base / "emilar", "emilar")
    watcher.adicionar_pasta(pasta_base / "clink", "clink")
    watcher.adicionar_pasta(pasta_base / "zeinimport", "zeinimport")
    
    return watcher


if __name__ == "__main__":
    """Executa file watcher standalone"""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║              FILE WATCHER - CONSOLIDAÇÃO AUTOMÁTICA DE FORNECEDORES          ║
╚══════════════════════════════════════════════════════════════════════════════╝

Este serviço monitora as pastas de fornecedores e processa automaticamente
novos arquivos CSV que chegam dos coletores.

Pastas monitoradas:
  • modulo02_motor_de_busca/dados/planilhas/emilar/
  • modulo02_motor_de_busca/dados/planilhas/clink/
  • modulo02_motor_de_busca/dados/planilhas/zeinimport/

Pressione Ctrl+C para encerrar.
    """)
    
    watcher = criar_file_watcher_padrao()
    watcher.iniciar()
