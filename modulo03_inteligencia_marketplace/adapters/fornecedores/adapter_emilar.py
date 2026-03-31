"""
Adapter para Fornecedor Emilar (Versão CSV)
Lê diretamente dos arquivos CSV exportados em dados/planilhas/emilar/
"""
import csv
from pathlib import Path
from typing import List, Optional
import sys

ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.core.entidades import ProdutoFornecedor


class AdapterEmilar:
    """
    Adapta dados do Emilar para a nova arquitetura de arbitragem
    
    Converte dados Emilar -> ProdutoFornecedor e fornece
    interface padronizada para acesso aos dados.
    
    Formatos suportados:
    - fornecedor_emilar_YYYY-MM-DD_*.csv (padrão)
    """
    
    def __init__(self, csv_path: Optional[str] = None):
        """
        Inicializa adapter
        
        Args:
            csv_path: Caminho para o CSV do Emilar
                     Se None, usa o padrão (dados/planilhas/emilar/*.csv)
        """
        if csv_path is None:
            # Procura o arquivo mais recente na pasta emilar
            planilhas_dir = ROOT_DIR / "dados" / "planilhas" / "emilar"
            
            if not planilhas_dir.exists():
                print(f"❌ Pasta Emilar não encontrada: {planilhas_dir}")
                self.csv_path = None
                return
            
            # Procura por arquivos CSV
            arquivos_emilar = list(planilhas_dir.glob("fornecedor_emilar_*.csv"))
            
            if arquivos_emilar:
                # Pega o mais recente
                csv_path = str(max(arquivos_emilar, key=lambda p: p.stat().st_mtime))
                print(f"📁 CSV Emilar encontrado: {Path(csv_path).name}")
            else:
                print("❌ Nenhum CSV Emilar encontrado")
                self.csv_path = None
                return
        
        self.csv_path = Path(csv_path)
    
    def _parse_valor(self, valor_str: str) -> float:
        """Converte string de valor para float (trata formato brasileiro)"""
        if not valor_str:
            return 0.0
        try:
            # Remove R$ e espaços, troca vírgula por ponto
            valor_limpo = valor_str.replace("R$", "").replace(" ", "").replace(",", ".")
            return float(valor_limpo)
        except (ValueError, TypeError):
            return 0.0
    
    def _parse_dimensao(self, dimensao_str: str) -> Optional[float]:
        """Extrai valor numérico de string de dimensão (ex: '6 cm' -> 6.0)"""
        if not dimensao_str:
            return None
        try:
            # Remove unidades e espaços
            valor_str = dimensao_str.replace("cm", "").replace(" ", "").replace(",", ".")
            return float(valor_str)
        except (ValueError, TypeError):
            return None
    
    def _converter_linha(self, linha: dict) -> Optional[ProdutoFornecedor]:
        """Converte uma linha do CSV para ProdutoFornecedor"""
        try:
            codigo = linha.get("codigo", "").strip()
            titulo = linha.get("titulo", "").strip()
            
            if not codigo or not titulo:
                return None
            
            preco_custo = self._parse_valor(linha.get("preco", "0"))
            
            # Se não tem preço, ignora
            if preco_custo <= 0:
                return None
            
            # Parse dimensões
            altura = self._parse_dimensao(linha.get("altura", ""))
            largura = self._parse_dimensao(linha.get("largura", ""))
            comprimento = self._parse_dimensao(linha.get("comprimento", ""))
            
            # Parse peso
            peso_str = linha.get("peso", "").replace("kg", "").replace(" ", "").replace(",", ".")
            peso = None
            if peso_str:
                try:
                    peso = float(peso_str)
                except:
                    peso = None
            
            # Tenta ler estoque do CSV, senão deixa 0 (desconhecido)
            estoque_str = linha.get("estoque", linha.get("quantidade", "")).strip()
            try:
                estoque = int(float(estoque_str)) if estoque_str else 0
            except (ValueError, TypeError):
                estoque = 0

            return ProdutoFornecedor(
                codigo=codigo,
                titulo=titulo,
                preco_custo=preco_custo,
                ean=linha.get("codigo_barras", "").strip() or None,
                mpn=linha.get("referencia", "").strip() or codigo,
                marca=linha.get("fornecedor", "Emilar"),
                peso_kg=peso,
                largura_cm=largura,
                altura_cm=altura,
                profundidade_cm=comprimento,
                url_imagem=linha.get("imagem", "").strip() or None,
                descricao=linha.get("descricao", "").strip() or None,
                categoria=linha.get("categoria", "").strip() or None,
                fornecedor="Emilar",
                estoque_disponivel=estoque,
                quantidade_minima=1,
                data_atualizacao=None
            )
        except Exception as e:
            return None
    
    def listar_produtos(self, apenas_com_preco: bool = True) -> List[ProdutoFornecedor]:
        """Lista todos os produtos do CSV"""
        produtos = []
        
        if not self.csv_path or not self.csv_path.exists():
            print(f"❌ Arquivo CSV não encontrado: {self.csv_path}")
            return []
        
        try:
            with open(self.csv_path, 'r', encoding='utf-8', newline='') as f:
                reader = csv.DictReader(f, delimiter=';')
                
                for linha in reader:
                    produto = self._converter_linha(linha)
                    
                    if produto:
                        if apenas_com_preco and produto.preco_custo <= 0:
                            continue
                        produtos.append(produto)
            
            print(f"📦 {len(produtos)} produtos Emilar carregados")
            
        except Exception as e:
            print(f"❌ Erro ao ler CSV Emilar: {e}")
            return []
        
        return produtos
    
    def buscar_por_codigo(self, codigo: str) -> Optional[ProdutoFornecedor]:
        """Busca produto por código"""
        produtos = self.listar_produtos()
        for p in produtos:
            if p.codigo == codigo:
                return p
        return None
    
    def buscar_por_ean(self, ean: str) -> Optional[ProdutoFornecedor]:
        """Busca produto por EAN/código de barras"""
        produtos = self.listar_produtos()
        for p in produtos:
            if p.ean == ean:
                return p
        return None
    
    def buscar_por_titulo(self, termo: str, limite: int = 10) -> List[ProdutoFornecedor]:
        """Busca produtos por termo no título"""
        produtos = self.listar_produtos()
        termo_lower = termo.lower()
        
        resultados = []
        for p in produtos:
            if termo_lower in p.titulo.lower():
                resultados.append(p)
                if len(resultados) >= limite:
                    break
        
        return resultados
    
    def obter_estatisticas(self) -> dict:
        """Obtém estatísticas do CSV"""
        produtos = self.listar_produtos(apenas_com_preco=True)
        
        if not produtos:
            return {
                "total_produtos": 0,
                "produtos_com_preco": 0,
                "preco_medio": 0,
                "produtos_com_ean": 0,
                "percentual_com_ean": 0
            }
        
        total = len(produtos)
        com_preco = len([p for p in produtos if p.preco_custo > 0])
        preco_medio = sum(p.preco_custo for p in produtos) / total
        com_ean = len([p for p in produtos if p.ean])
        
        return {
            "total_produtos": total,
            "produtos_com_preco": com_preco,
            "preco_medio": round(preco_medio, 2),
            "produtos_com_ean": com_ean,
            "percentual_com_ean": round((com_ean / total * 100), 1)
        }
    
    def verificar_csv_disponivel(self) -> bool:
        """Verifica se CSV existe e tem dados"""
        if not self.csv_path or not self.csv_path.exists():
            return False
        
        try:
            produtos = self.listar_produtos()
            return len(produtos) > 0
        except:
            return False
