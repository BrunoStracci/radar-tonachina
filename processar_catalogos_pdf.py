"""
Processador de Catálogos PDF - Radar Tonachina
Extrai produtos de catálogos PDF e converte para CSV

Uso:
1. Baixe os PDFs das pastas do Google Drive
2. Coloque na pasta 'dados/fornecedores_novos/'
3. Execute: python processar_catalogos_pdf.py

Fornecedores suportados:
- Clear tech
- Flexgold
- Onyxtrade
"""

import os
import re
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Try to import PDF libraries
try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False
    logger.warning("pdfplumber não instalado. Tentando PyPDF2...")

try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False
    logger.warning("PyPDF2 não instalado.")

if not PDFPLUMBER_AVAILABLE and not PYPDF2_AVAILABLE:
    logger.error("Nenhuma biblioteca PDF disponível. Instale pdfplumber ou PyPDF2.")
    print("Execute: pip install pdfplumber")


class ProcessadorCatalogoPDF:
    """Processa catálogos PDF de fornecedores"""
    
    def __init__(self, pasta_entrada: str = "dados/fornecedores_novos", 
                 pasta_saida: str = "dados/processados"):
        self.pasta_entrada = Path(pasta_entrada)
        self.pasta_saida = Path(pasta_saida)
        self.pasta_saida.mkdir(parents=True, exist_ok=True)
        
    def extrair_texto_pdf(self, caminho_pdf: Path) -> str:
        """Extrai texto completo do PDF"""
        texto_completo = ""
        
        if PDFPLUMBER_AVAILABLE:
            try:
                with pdfplumber.open(caminho_pdf) as pdf:
                    for pagina in pdf.pages:
                        texto = pagina.extract_text()
                        if texto:
                            texto_completo += texto + "\n"
                logger.info(f"Extraído {len(texto_completo)} caracteres com pdfplumber")
            except Exception as e:
                logger.error(f"Erro pdfplumber: {e}")
                
        elif PYPDF2_AVAILABLE:
            try:
                with open(caminho_pdf, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    for pagina in pdf_reader.pages:
                        texto_completo += pagina.extract_text() + "\n"
                logger.info(f"Extraído {len(texto_completo)} caracteres com PyPDF2")
            except Exception as e:
                logger.error(f"Erro PyPDF2: {e}")
        
        return texto_completo
    
    def detectar_fornecedor(self, texto: str, nome_arquivo: str) -> str:
        """Detecta qual fornecedor baseado no texto ou nome do arquivo"""
        nome_lower = nome_arquivo.lower()
        
        if "clear" in nome_lower or "caldeira" in nome_lower:
            return "Clear Tech"
        elif "flexgold" in nome_lower or "flex" in nome_lower:
            return "Flexgold"
        elif "onyx" in nome_lower or "onyxtrade" in nome_lower:
            return "Onyxtrade"
        
        # Detecta pelo conteúdo
        if "clear" in texto.lower() or "ap caldeira" in texto.lower():
            return "Clear Tech"
        elif "flexgold" in texto.lower():
            return "Flexgold"
        elif "onyx" in texto.lower():
            return "Onyxtrade"
        
        return "Desconhecido"
    
    def extrair_produtos_clear_tech(self, texto: str) -> List[Dict]:
        """Extrai produtos do formato Clear Tech (AP Caldeira)"""
        produtos = []
        
        # Padrões comuns em catálogos de caldeiras/aquecedores
        # Procura por: Código, Descrição, Preço
        
        linhas = texto.split('\n')
        produto_atual = {}
        
        for linha in linhas:
            linha = linha.strip()
            if not linha:
                continue
            
            # Detecta código de produto (geralmente números/letras)
            codigo_match = re.search(r'^(\w{3,10})\s+(.+)$', linha)
            if codigo_match:
                if produto_atual and 'codigo' in produto_atual:
                    produtos.append(produto_atual)
                
                produto_atual = {
                    'codigo': codigo_match.group(1),
                    'titulo': codigo_match.group(2),
                    'fornecedor': 'Clear Tech'
                }
            
            # Detecta preço
            preco_match = re.search(r'R\$\s*([\d.,]+)', linha)
            if preco_match and produto_atual:
                preco_str = preco_match.group(1).replace('.', '').replace(',', '.')
                try:
                    produto_atual['preco'] = float(preco_str)
                except:
                    pass
            
            # Detecta especificações
            if 'kw' in linha.lower() or 'litros' in linha.lower() or 'btu' in linha.lower():
                if produto_atual and 'descricao' not in produto_atual:
                    produto_atual['descricao'] = linha
                elif produto_atual:
                    produto_atual['descricao'] += " " + linha
        
        if produto_atual and 'codigo' in produto_atual:
            produtos.append(produto_atual)
        
        return produtos
    
    def extrair_produtos_generico(self, texto: str, fornecedor: str) -> List[Dict]:
        """Extrai produtos de formato genérico"""
        produtos = []
        
        # Divide em blocos (parágrafos)
        blocos = re.split(r'\n\s*\n', texto)
        
        for bloco in blocos:
            bloco = bloco.strip()
            if len(bloco) < 10:  # Ignora blocos muito pequenos
                continue
            
            produto = {
                'fornecedor': fornecedor,
                'descricao_bloco': bloco[:200]  # Primeiros 200 caracteres
            }
            
            # Tenta extrair código
            codigo_match = re.search(r'(\w{3,15})', bloco)
            if codigo_match:
                produto['codigo'] = codigo_match.group(1)
            
            # Tenta extrair preço
            preco_match = re.search(r'R\$\s*([\d.,]+(?:,\d{2})?)', bloco)
            if preco_match:
                preco_str = preco_match.group(1).replace('.', '').replace(',', '.')
                try:
                    produto['preco'] = float(preco_str)
                except:
                    pass
            
            # Tenta extrair descrição/título
            linhas = bloco.split('\n')
            if linhas:
                produto['titulo'] = linhas[0][:100]
            
            if 'codigo' in produto or 'titulo' in produto:
                produtos.append(produto)
        
        return produtos
    
    def processar_pdf(self, caminho_pdf: Path) -> pd.DataFrame:
        """Processa um arquivo PDF e retorna DataFrame"""
        logger.info(f"\n{'='*60}")
        logger.info(f"Processando: {caminho_pdf.name}")
        logger.info(f"{'='*60}")
        
        # Extrai texto
        texto = self.extrair_texto_pdf(caminho_pdf)
        
        if not texto:
            logger.error(f"Não foi possível extrair texto de {caminho_pdf.name}")
            return pd.DataFrame()
        
        # Detecta fornecedor
        fornecedor = self.detectar_fornecedor(texto, caminho_pdf.name)
        logger.info(f"Fornecedor detectado: {fornecedor}")
        
        # Extrai produtos baseado no fornecedor
        if fornecedor == "Clear Tech":
            produtos = self.extrair_produtos_clear_tech(texto)
        else:
            produtos = self.extrair_produtos_generico(texto, fornecedor)
        
        logger.info(f"Produtos extraídos: {len(produtos)}")
        
        # Cria DataFrame
        df = pd.DataFrame(produtos)
        
        # Adiciona metadados
        df['fonte'] = caminho_pdf.name
        df['data_processamento'] = pd.Timestamp.now()
        
        return df
    
    def processar_todos(self) -> Dict[str, pd.DataFrame]:
        """Processa todos os PDFs na pasta de entrada"""
        resultados = {}
        
        # Encontra todos os PDFs
        pdfs = list(self.pasta_entrada.glob("*.pdf"))
        
        if not pdfs:
            logger.warning(f"Nenhum PDF encontrado em {self.pasta_entrada}")
            logger.info("Crie a pasta e coloque os PDFs dos fornecedores lá.")
            return resultados
        
        logger.info(f"Encontrados {len(pdfs)} PDF(s) para processar")
        
        for pdf in pdfs:
            try:
                df = self.processar_pdf(pdf)
                if not df.empty:
                    resultados[pdf.name] = df
                    
                    # Salva CSV individual
                    nome_csv = pdf.stem + "_processado.csv"
                    caminho_csv = self.pasta_saida / nome_csv
                    df.to_csv(caminho_csv, index=False, encoding='utf-8-sig')
                    logger.info(f"Salvo: {caminho_csv}")
                    
            except Exception as e:
                logger.error(f"Erro ao processar {pdf.name}: {e}")
        
        # Consolida todos em um único arquivo
        if resultados:
            df_consolidado = pd.concat(resultados.values(), ignore_index=True)
            caminho_consolidado = self.pasta_saida / "catalogos_consolidados.csv"
            df_consolidado.to_csv(caminho_consolidado, index=False, encoding='utf-8-sig')
            logger.info(f"\nConsolidado salvo: {caminho_consolidado}")
            logger.info(f"Total de produtos: {len(df_consolidado)}")
        
        return resultados


def main():
    """Função principal"""
    print("="*70)
    print("PROCESSADOR DE CATÁLOGOS PDF - RADAR TONACHINA")
    print("="*70)
    print()
    
    # Verifica instalação
    if not PDFPLUMBER_AVAILABLE and not PYPDF2_AVAILABLE:
        print("❌ ERRO: Bibliotecas PDF não instaladas")
        print()
        print("Instale com um dos comandos:")
        print("   pip install pdfplumber")
        print("   ou")
        print("   pip install PyPDF2")
        return
    
    print("✅ Bibliotecas PDF disponíveis")
    print()
    
    # Cria processador
    processador = ProcessadorCatalogoPDF()
    
    # Processa todos os PDFs
    resultados = processador.processar_todos()
    
    if resultados:
        print()
        print("="*70)
        print("PROCESSAMENTO CONCLUÍDO!")
        print("="*70)
        print()
        print(f"Arquivos CSV salvos em: {processador.pasta_saida}")
        print()
        print("Próximos passos:")
        print("1. Revise os CSVs gerados")
        print("2. Corrija manualmente se necessário")
        print("3. Mova para a pasta 'dados/' do sistema")
        print("4. Execute o pipeline de consolidação")
    else:
        print()
        print("⚠️  Nenhum PDF processado.")
        print()
        print("Instruções:")
        print("1. Baixe os PDFs das pastas do Google Drive")
        print("2. Coloque em: dados/fornecedores_novos/")
        print("3. Execute este script novamente")


if __name__ == "__main__":
    main()
