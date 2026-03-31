"""
Consolidador de Fornecedores - Unifica dados heterogêneos de múltiplos fornecedores

Funcionalidades:
- Mapeia campos específicos de cada fornecedor para schema unificado
- Normaliza valores (preços, dimensões, códigos)
- Extrai atributos via regex e NLP
- Gera IDs únicos e detecta duplicatas
"""

import re
import uuid
import hashlib
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path
import csv

import sys
ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.core.produto_unificado import (
    ProdutoUnificado,
    PrecoProduto,
    CodigosProduto,
    DimensoesProduto,
    ImagensProduto,
    CategorizacaoML,
    EmbeddingsProduto
)


class NormalizadorCampos:
    """Normaliza valores de campos para formatos padronizados"""
    
    @staticmethod
    def normalizar_preco(valor: str) -> Optional[float]:
        """
        Converte string de preço para float
        Ex: "R$ 5,49" -> 5.49
        """
        if not valor:
            return None
        
        # Remove símbolos e espaços
        valor_limpo = re.sub(r'[R$\s]', '', valor)
        # Substitui vírgula por ponto
        valor_limpo = valor_limpo.replace(',', '.')
        
        try:
            return float(valor_limpo)
        except (ValueError, TypeError):
            return None
    
    @staticmethod
    def normalizar_dimensao(valor: str) -> Optional[float]:
        """
        Extrai valor numérico de dimensão
        Ex: "10cm" -> 10.0, "5.5 cm" -> 5.5
        """
        if not valor:
            return None
        
        # Remove texto e mantém apenas números e ponto/vírgula
        match = re.search(r'(\d+[.,]?\d*)', str(valor))
        if match:
            valor_limpo = match.group(1).replace(',', '.')
            try:
                return float(valor_limpo)
            except ValueError:
                return None
        return None
    
    @staticmethod
    def normalizar_peso(valor: str) -> Optional[float]:
        """
        Converte peso para kg
        Ex: "500g" -> 0.5, "1.5kg" -> 1.5
        """
        if not valor:
            return None
        
        valor_str = str(valor).lower()
        
        # Extrai número
        match = re.search(r'(\d+[.,]?\d*)', valor_str)
        if not match:
            return None
        
        numero = float(match.group(1).replace(',', '.'))
        
        # Converte para kg se necessário
        if 'g' in valor_str and 'kg' not in valor_str:
            return numero / 1000
        return numero
    
    @staticmethod
    def extrair_ean(valor: str) -> Optional[str]:
        """Extrai e valida código EAN13"""
        if not valor:
            return None
        
        # Remove caracteres não numéricos
        ean = re.sub(r'\D', '', str(valor))
        
        # EAN13 tem 13 dígitos
        if len(ean) == 13:
            return ean
        # EAN8 tem 8 dígitos
        elif len(ean) == 8:
            return ean
        
        return None
    
    @staticmethod
    def limpar_texto(texto: str) -> str:
        """Remove caracteres especiais e normaliza espaços"""
        if not texto:
            return ""
        
        # Remove múltiplos espaços
        texto = re.sub(r'\s+', ' ', texto)
        # Remove espaços no início e fim
        texto = texto.strip()
        
        return texto


class MapeadorEmilar:
    """Mapeia dados do fornecedor Emilar para schema unificado"""
    
    @staticmethod
    def mapear(dados_csv: Dict[str, str]) -> ProdutoUnificado:
        """
        Mapeia CSV Emilar para ProdutoUnificado
        
        Campos Emilar:
        url, titulo, codigo, preco, preco_promocional, categoria, subcategoria,
        fornecedor, imagem, altura, largura, comprimento, dimensoes, peso,
        descricao, composicao, tamanho, contem, cor, validade, referencia, codigo_barras
        """
        norm = NormalizadorCampos()
        
        # Gera ID único baseado em fornecedor + código
        id_interno = str(uuid.uuid5(
            uuid.NAMESPACE_DNS,
            f"emilar_{dados_csv.get('codigo', '')}"
        ))
        
        # Preço
        preco = PrecoProduto(
            valor_unitario=norm.normalizar_preco(dados_csv.get('preco', '0')) or 0.0,
            valor_promocional=norm.normalizar_preco(dados_csv.get('preco_promocional')),
            qtd_minima=1
        )
        
        # Códigos
        codigos = CodigosProduto(
            sku_fornecedor=dados_csv.get('codigo'),
            codigo_barras=norm.extrair_ean(dados_csv.get('codigo_barras')),
            referencia=dados_csv.get('referencia')
        )
        
        # Dimensões
        dimensoes = DimensoesProduto(
            altura_cm=norm.normalizar_dimensao(dados_csv.get('altura')),
            largura_cm=norm.normalizar_dimensao(dados_csv.get('largura')),
            comprimento_cm=norm.normalizar_dimensao(dados_csv.get('comprimento')),
            peso_kg=norm.normalizar_peso(dados_csv.get('peso'))
        )
        
        # Imagens
        imagens = ImagensProduto(
            imagem_principal=dados_csv.get('imagem') if dados_csv.get('imagem') else None
        )
        
        # Atributos extras específicos do Emilar
        atributos_extras = {}
        if dados_csv.get('dimensoes'):
            atributos_extras['dimensoes_texto'] = dados_csv['dimensoes']
        if dados_csv.get('contem'):
            atributos_extras['contem'] = dados_csv['contem']
        if dados_csv.get('validade'):
            atributos_extras['validade'] = dados_csv['validade']
        
        return ProdutoUnificado(
            id_interno=id_interno,
            fornecedor="Emilar",
            titulo=norm.limpar_texto(dados_csv.get('titulo', '')),
            preco=preco,
            codigos=codigos,
            dimensoes=dimensoes,
            imagens=imagens,
            categorizacao=CategorizacaoML(),
            embeddings=EmbeddingsProduto(),
            descricao=norm.limpar_texto(dados_csv.get('descricao', '')),
            cor=dados_csv.get('cor'),
            composicao=dados_csv.get('composicao'),
            tamanho=dados_csv.get('tamanho'),
            url_produto=dados_csv.get('url'),
            categoria_fornecedor=dados_csv.get('categoria'),
            subcategoria_fornecedor=dados_csv.get('subcategoria'),
            atributos_extras=atributos_extras
        )


class MapeadorClink:
    """Mapeia dados do fornecedor Clink para schema unificado"""
    
    @staticmethod
    def mapear(dados_csv: Dict[str, str]) -> ProdutoUnificado:
        """
        Mapeia CSV Clink para ProdutoUnificado
        
        Campos Clink:
        fornecedor, codigo_produto, titulo, ean13, valor_unitario, valor_caixa,
        qtd_caixa_master, qtd_minima, peso_liquido_produto, peso_bruto_produto,
        altura_produto, largura_produto, comprimento_produto, peso_liquido_caixa,
        peso_bruto_caixa, altura_caixa, largura_caixa, comprimento_caixa,
        cubagem_caixa, cor, tipo_embalagem, material, tributa_ipi,
        codigo_barras_caixa, categoria, url_produto, url_imagem, descricao_completa
        """
        norm = NormalizadorCampos()
        
        # Gera ID único
        id_interno = str(uuid.uuid5(
            uuid.NAMESPACE_DNS,
            f"clink_{dados_csv.get('codigo_produto', '')}"
        ))
        
        # Preço
        preco = PrecoProduto(
            valor_unitario=float(dados_csv.get('valor_unitario', 0)),
            valor_caixa=float(dados_csv.get('valor_caixa', 0)) if dados_csv.get('valor_caixa') else None,
            qtd_minima=int(dados_csv.get('qtd_minima', 1)),
            qtd_caixa_master=int(dados_csv.get('qtd_caixa_master', 0)) if dados_csv.get('qtd_caixa_master') else None
        )
        
        # Códigos
        codigos = CodigosProduto(
            sku_fornecedor=dados_csv.get('codigo_produto'),
            ean13=norm.extrair_ean(dados_csv.get('ean13')),
            codigo_barras=norm.extrair_ean(dados_csv.get('codigo_barras_caixa'))
        )
        
        # Dimensões (Clink tem dados muito completos)
        dimensoes = DimensoesProduto(
            altura_cm=float(dados_csv.get('altura_produto', 0)) if dados_csv.get('altura_produto') else None,
            largura_cm=float(dados_csv.get('largura_produto', 0)) if dados_csv.get('largura_produto') else None,
            comprimento_cm=float(dados_csv.get('comprimento_produto', 0)) if dados_csv.get('comprimento_produto') else None,
            peso_kg=float(dados_csv.get('peso_liquido_produto', 0)) if dados_csv.get('peso_liquido_produto') else None,
            altura_caixa_cm=float(dados_csv.get('altura_caixa', 0)) if dados_csv.get('altura_caixa') else None,
            largura_caixa_cm=float(dados_csv.get('largura_caixa', 0)) if dados_csv.get('largura_caixa') else None,
            comprimento_caixa_cm=float(dados_csv.get('comprimento_caixa', 0)) if dados_csv.get('comprimento_caixa') else None,
            peso_caixa_kg=float(dados_csv.get('peso_bruto_caixa', 0)) if dados_csv.get('peso_bruto_caixa') else None,
            cubagem_m3=float(dados_csv.get('cubagem_caixa', 0)) if dados_csv.get('cubagem_caixa') else None
        )
        
        # Imagens
        imagens = ImagensProduto(
            imagem_principal=dados_csv.get('url_imagem') if dados_csv.get('url_imagem') else None
        )
        
        # Atributos extras
        atributos_extras = {
            'tipo_embalagem': dados_csv.get('tipo_embalagem'),
            'tributa_ipi': dados_csv.get('tributa_ipi'),
            'peso_bruto_produto': dados_csv.get('peso_bruto_produto')
        }
        
        return ProdutoUnificado(
            id_interno=id_interno,
            fornecedor="Clink",
            titulo=norm.limpar_texto(dados_csv.get('titulo', '')),
            preco=preco,
            codigos=codigos,
            dimensoes=dimensoes,
            imagens=imagens,
            categorizacao=CategorizacaoML(),
            embeddings=EmbeddingsProduto(),
            descricao=norm.limpar_texto(dados_csv.get('descricao_completa', '')),
            cor=dados_csv.get('cor'),
            material=dados_csv.get('material'),
            url_produto=dados_csv.get('url_produto'),
            categoria_fornecedor=dados_csv.get('categoria'),
            atributos_extras=atributos_extras
        )


class MapeadorZeinimport:
    """Mapeia dados do fornecedor Zeinimport para schema unificado"""
    
    @staticmethod
    def mapear(dados_csv: Dict[str, str]) -> ProdutoUnificado:
        """
        Mapeia CSV Zeinimport para ProdutoUnificado
        
        Campos Zeinimport:
        url, titulo, codigo, ncm, codigo_barras, embalagem, caixa_com, ipi,
        valor, categoria, subcategoria, fornecedor, imagem, inmetro
        """
        norm = NormalizadorCampos()
        
        # Gera ID único
        id_interno = str(uuid.uuid5(
            uuid.NAMESPACE_DNS,
            f"zeinimport_{dados_csv.get('codigo', '')}"
        ))
        
        # Preço
        preco = PrecoProduto(
            valor_unitario=norm.normalizar_preco(dados_csv.get('valor', '0')) or 0.0,
            qtd_minima=1
        )
        
        # Códigos
        codigos = CodigosProduto(
            sku_fornecedor=dados_csv.get('codigo'),
            codigo_barras=norm.extrair_ean(dados_csv.get('codigo_barras')),
            ncm=dados_csv.get('ncm'),
            inmetro=dados_csv.get('inmetro')
        )
        
        # Imagens
        imagens = ImagensProduto(
            imagem_principal=dados_csv.get('imagem') if dados_csv.get('imagem') else None
        )
        
        # Atributos extras
        atributos_extras = {
            'embalagem': dados_csv.get('embalagem'),
            'caixa_com': dados_csv.get('caixa_com'),
            'ipi': dados_csv.get('ipi')
        }
        
        return ProdutoUnificado(
            id_interno=id_interno,
            fornecedor="Zeinimport",
            titulo=norm.limpar_texto(dados_csv.get('titulo', '')),
            preco=preco,
            codigos=codigos,
            dimensoes=DimensoesProduto(),
            imagens=imagens,
            categorizacao=CategorizacaoML(),
            embeddings=EmbeddingsProduto(),
            url_produto=dados_csv.get('url'),
            categoria_fornecedor=dados_csv.get('categoria'),
            subcategoria_fornecedor=dados_csv.get('subcategoria'),
            atributos_extras=atributos_extras
        )


class ConsolidadorFornecedores:
    """
    Consolidador principal - processa CSVs de múltiplos fornecedores
    e gera base unificada
    """
    
    MAPEADORES = {
        'emilar': MapeadorEmilar,
        'clink': MapeadorClink,
        'zeinimport': MapeadorZeinimport
    }
    
    def __init__(self):
        self.produtos_unificados: List[ProdutoUnificado] = []
        self.erros: List[Dict[str, Any]] = []
    
    def processar_csv(self, caminho_csv: Path, fornecedor: str) -> int:
        """
        Processa CSV de um fornecedor específico
        
        Args:
            caminho_csv: Caminho para arquivo CSV
            fornecedor: Nome do fornecedor (emilar, clink, zeinimport)
        
        Returns:
            Número de produtos processados
        """
        fornecedor_lower = fornecedor.lower()
        
        if fornecedor_lower not in self.MAPEADORES:
            raise ValueError(f"Fornecedor '{fornecedor}' não suportado. Use: {list(self.MAPEADORES.keys())}")
        
        mapeador = self.MAPEADORES[fornecedor_lower]
        produtos_processados = 0
        
        try:
            # Detecta delimitador (Emilar usa ;, outros usam ,)
            delimiter = ';' if fornecedor_lower == 'emilar' else ','
            
            with open(caminho_csv, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f, delimiter=delimiter)
                
                for idx, row in enumerate(reader, start=1):
                    try:
                        produto = mapeador.mapear(row)
                        self.produtos_unificados.append(produto)
                        produtos_processados += 1
                    except Exception as e:
                        self.erros.append({
                            'linha': idx,
                            'fornecedor': fornecedor,
                            'erro': str(e),
                            'dados': row
                        })
        
        except Exception as e:
            raise Exception(f"Erro ao processar CSV {caminho_csv}: {e}")
        
        return produtos_processados
    
    def processar_multiplos_csvs(self, arquivos: List[tuple]) -> Dict[str, int]:
        """
        Processa múltiplos CSVs de diferentes fornecedores
        
        Args:
            arquivos: Lista de tuplas (caminho_csv, nome_fornecedor)
        
        Returns:
            Dicionário com estatísticas de processamento
        """
        stats = {
            'total_processados': 0,
            'por_fornecedor': {},
            'total_erros': 0
        }
        
        for caminho, fornecedor in arquivos:
            try:
                n_produtos = self.processar_csv(Path(caminho), fornecedor)
                stats['por_fornecedor'][fornecedor] = n_produtos
                stats['total_processados'] += n_produtos
            except Exception as e:
                self.erros.append({
                    'arquivo': str(caminho),
                    'fornecedor': fornecedor,
                    'erro': str(e)
                })
        
        stats['total_erros'] = len(self.erros)
        return stats
    
    def exportar_json(self, caminho_saida: Path):
        """Exporta produtos unificados para JSON"""
        import json
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            dados = [p.to_dict() for p in self.produtos_unificados]
            json.dump(dados, f, ensure_ascii=False, indent=2)
    
    def exportar_csv_unificado(self, caminho_saida: Path):
        """Exporta produtos para CSV unificado (campos principais)"""
        if not self.produtos_unificados:
            return
        
        campos = [
            'id_interno', 'fornecedor', 'titulo', 'preco_unitario', 'preco_promocional',
            'sku_fornecedor', 'ean13', 'codigo_barras', 'ncm',
            'altura_cm', 'largura_cm', 'comprimento_cm', 'peso_kg',
            'marca', 'cor', 'material', 'categoria_fornecedor', 'subcategoria_fornecedor',
            'url_produto', 'imagem_principal', 'categoria_shopee', 'categoria_ml'
        ]
        
        with open(caminho_saida, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=campos)
            writer.writeheader()
            
            for p in self.produtos_unificados:
                row = {
                    'id_interno': p.id_interno,
                    'fornecedor': p.fornecedor,
                    'titulo': p.titulo,
                    'preco_unitario': p.preco.valor_unitario,
                    'preco_promocional': p.preco.valor_promocional or '',
                    'sku_fornecedor': p.codigos.sku_fornecedor or '',
                    'ean13': p.codigos.ean13 or '',
                    'codigo_barras': p.codigos.codigo_barras or '',
                    'ncm': p.codigos.ncm or '',
                    'altura_cm': p.dimensoes.altura_cm or '',
                    'largura_cm': p.dimensoes.largura_cm or '',
                    'comprimento_cm': p.dimensoes.comprimento_cm or '',
                    'peso_kg': p.dimensoes.peso_kg or '',
                    'marca': p.marca or '',
                    'cor': p.cor or '',
                    'material': p.material or '',
                    'categoria_fornecedor': p.categoria_fornecedor or '',
                    'subcategoria_fornecedor': p.subcategoria_fornecedor or '',
                    'url_produto': p.url_produto or '',
                    'imagem_principal': p.imagens.imagem_principal or '',
                    'categoria_shopee': p.categorizacao.categoria_shopee or '',
                    'categoria_ml': p.categorizacao.categoria_ml or ''
                }
                writer.writerow(row)
    
    def obter_estatisticas(self) -> Dict[str, Any]:
        """Retorna estatísticas da consolidação"""
        if not self.produtos_unificados:
            return {}
        
        stats = {
            'total_produtos': len(self.produtos_unificados),
            'por_fornecedor': {},
            'com_ean': 0,
            'com_imagem': 0,
            'com_dimensoes': 0,
            'preco_medio': 0.0
        }
        
        precos = []
        for p in self.produtos_unificados:
            # Por fornecedor
            if p.fornecedor not in stats['por_fornecedor']:
                stats['por_fornecedor'][p.fornecedor] = 0
            stats['por_fornecedor'][p.fornecedor] += 1
            
            # Estatísticas
            if p.codigos.ean13:
                stats['com_ean'] += 1
            if p.imagens.imagem_principal:
                stats['com_imagem'] += 1
            if p.dimensoes.altura_cm or p.dimensoes.peso_kg:
                stats['com_dimensoes'] += 1
            
            precos.append(p.preco.preco_efetivo())
        
        stats['preco_medio'] = sum(precos) / len(precos) if precos else 0.0
        stats['preco_minimo'] = min(precos) if precos else 0.0
        stats['preco_maximo'] = max(precos) if precos else 0.0
        
        return stats
