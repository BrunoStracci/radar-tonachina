"""
Adapter para Fornecedor Zeinimport (Versão CSV)
Lê diretamente dos arquivos CSV exportados em dados/planilhas/zeinimport/
"""
import csv
from pathlib import Path
from typing import List, Optional
import sys
import re

ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.core.entidades import ProdutoFornecedor


class AdapterZeinimport:
    """
    Adapta dados do Zeinimport para a nova arquitetura de arbitragem
    
    Converte dados Zeinimport -> ProdutoFornecedor e fornece
    interface padronizada para acesso aos dados.
    
    Formatos suportados:
    - fornecedor_zeinimport_YYYY-MM-DD.csv (padrão)
    - fornecedor_zeinimport_YYYY-MM-DD_com_imagens_*.csv (com imagens)
    """
    
    def __init__(self, csv_path: Optional[str] = None):
        """
        Inicializa adapter
        
        Args:
            csv_path: Caminho para o CSV do Zeinimport
                     Se None, usa o padrão (dados/planilhas/zeinimport/*.csv)
        """
        if csv_path is None:
            # Procura o arquivo mais recente na pasta zeinimport
            planilhas_dir = ROOT_DIR / "dados" / "planilhas" / "zeinimport"
            
            if not planilhas_dir.exists():
                print(f"❌ Pasta Zeinimport não encontrada: {planilhas_dir}")
                self.csv_path = None
                return
            
            # Procura por arquivos CSV
            arquivos_zein = list(planilhas_dir.glob("fornecedor_zeinimport_*.csv"))
            
            if arquivos_zein:
                # Pega o mais recente
                csv_path = str(max(arquivos_zein, key=lambda p: p.stat().st_mtime))
                print(f"📁 CSV Zeinimport encontrado: {Path(csv_path).name}")
            else:
                print("❌ Nenhum CSV Zeinimport encontrado")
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
    
    def _parse_quantidade_caixa(self, caixa_str: str) -> int:
        """Extrai quantidade da string 'caixa_com' (ex: '240 Unidade(s)')"""
        if not caixa_str:
            return 1
        try:
            # Extrai o primeiro número
            match = re.search(r'(\d+)', caixa_str)
            if match:
                return int(match.group(1))
            return 1
        except:
            return 1
    
    def _converter_linha(self, linha: dict) -> Optional[ProdutoFornecedor]:
        """Converte uma linha do CSV para ProdutoFornecedor"""
        try:
            codigo = linha.get("codigo", "").strip()
            titulo = linha.get("titulo", "").strip()
            
            if not codigo or not titulo:
                return None
            
            preco_custo = self._parse_valor(linha.get("valor", "0"))
            
            # Se não tem preço, ignora
            if preco_custo <= 0:
                return None
            
            # Quantidade mínima é baseada na caixa
            quantidade_caixa = self._parse_quantidade_caixa(linha.get("caixa_com", ""))
            
            return ProdutoFornecedor(
                codigo=codigo,
                titulo=titulo,
                preco_custo=preco_custo,
                ean=linha.get("codigo_barras", "").strip() or None,
                mpn=codigo,
                marca=linha.get("fornecedor", "Zeinimport"),
                peso_kg=None,  # Zein não fornece peso
                largura_cm=None,
                altura_cm=None,
                profundidade_cm=None,
                url_imagem=linha.get("imagem", "").strip() or None,
                descricao=None,
                categoria=linha.get("categoria", "").strip() or None,
                fornecedor="Zeinimport",
                estoque_disponivel=999,
                quantidade_minima=quantidade_caixa,  # Mínimo é a caixa completa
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
            
            print(f"📦 {len(produtos)} produtos Zeinimport carregados")
            
        except Exception as e:
            print(f"❌ Erro ao ler CSV Zeinimport: {e}")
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
