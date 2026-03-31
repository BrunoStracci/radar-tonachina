"""
Adapter para Coletor Clink (Versão CSV)
Lê diretamente dos arquivos CSV exportados em dados/planilhas/
"""

import csv
from pathlib import Path
from typing import List, Optional
import sys

ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.core.entidades import ProdutoFornecedor


class AdapterClink:
    """
    Adapta coletor Clink para a nova arquitetura de arbitragem
    
    Converte ProdutoClink -> ProdutoFornecedor e fornece
    interface padronizada para acesso aos dados.
    """
    
    def __init__(self, csv_path: Optional[str] = None):
        """
        Inicializa adapter
        
        Args:
            csv_path: Caminho para o CSV do Clink
                     Se None, usa o padrão (dados/planilhas/fornecedor_clink_*.csv)
        """
        if csv_path is None:
            # Procura o arquivo mais recente na pasta dados/planilhas ou dados/planilhas/clink
            planilhas_dir = ROOT_DIR / "dados" / "planilhas"
            arquivos_clink = list(planilhas_dir.glob("fornecedor_clink_*.csv"))
            # Também procura na subpasta clink
            arquivos_clink.extend(list(planilhas_dir.glob("clink/fornecedor_clink_*.csv")))
            
            if arquivos_clink:
                # Pega o mais recente
                csv_path = str(max(arquivos_clink, key=lambda p: p.stat().st_mtime))
                print(f"📁 CSV encontrado: {Path(csv_path).name}")
            else:
                csv_path = str(planilhas_dir / "clink" / "fornecedor_clink_2026-03-29.csv")
        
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
    
    def _converter_linha(self, linha: dict) -> Optional[ProdutoFornecedor]:
        """Converte uma linha do CSV para ProdutoFornecedor"""
        try:
            codigo = linha.get("Codigo do produto (SKU Fornecedor)", "").strip()
            titulo = linha.get("Titulo", "").strip()
            
            if not codigo or not titulo:
                return None
            
            preco_custo = self._parse_valor(linha.get("Valor Unitario (R$)", "0"))
            
            # Se não tem preço, ignora
            if preco_custo <= 0:
                return None
            
            return ProdutoFornecedor(
                codigo=codigo,
                titulo=titulo,
                preco_custo=preco_custo,
                ean=linha.get("EAN13", "").strip() or None,
                mpn=codigo,
                marca="Clink Import",
                peso_kg=self._parse_valor(linha.get("Peso Liquido do Produto (kg)", "0")) or None,
                largura_cm=self._parse_valor(linha.get("Largura do Produto (cm)", "0")) or None,
                altura_cm=self._parse_valor(linha.get("Altura do Produto (cm)", "0")) or None,
                profundidade_cm=self._parse_valor(linha.get("Comprimento do Produto (cm)", "0")) or None,
                url_imagem=linha.get("URL da Imagem", "").strip() or None,
                descricao=linha.get("Descricao", "").strip() or None,
                categoria=linha.get("Categoria", "").strip() or None,
                fornecedor="Clink",
                estoque_disponivel=999,
                quantidade_minima=int(self._parse_valor(linha.get("Quantidade Minima", "1"))),
                data_atualizacao=None
            )
        except Exception as e:
            return None
    
    def listar_produtos(self, apenas_com_preco: bool = True) -> List[ProdutoFornecedor]:
        """Lista todos os produtos do CSV"""
        produtos = []
        
        if not self.csv_path.exists():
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
        
        except Exception as e:
            print(f"❌ Erro ao ler CSV: {e}")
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
        """Busca produto por EAN"""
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
        if not self.csv_path.exists():
            return False
        
        try:
            produtos = self.listar_produtos()
            return len(produtos) > 0
        except:
            return False
