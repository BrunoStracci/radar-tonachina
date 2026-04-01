"""
Processa catálogos de fornecedores da pasta Downloads
Autodetecta PDFs com data de hoje e extrai produtos
"""

import os
import re
import shutil
import pandas as pd
from pathlib import Path
from datetime import datetime, date
from typing import List, Dict, Any
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

# Caminhos
DOWNLOADS = Path.home() / "Downloads"
DESTINO = Path("dados/fornecedores_novos")
DESTINO.mkdir(parents=True, exist_ok=True)

def encontrar_pdfs_recentes(dias=7):
    """Encontra PDFs na pasta Downloads dos últimos N dias"""
    from datetime import timedelta
    data_limite = date.today() - timedelta(days=dias)
    pdfs = []
    
    for arquivo in DOWNLOADS.glob("*.pdf"):
        data_mod = datetime.fromtimestamp(arquivo.stat().st_mtime).date()
        if data_mod >= data_limite:
            pdfs.append(arquivo)
            logger.info(f"[PDF] Encontrado: {arquivo.name} ({data_mod})")
    
    return pdfs

def identificar_fornecedor(nome_arquivo: str) -> str:
    """Identifica fornecedor pelo nome do arquivo"""
    nome = nome_arquivo.lower()
    
    # Remove extensão e caracteres especiais para análise
    nome_base = nome.replace('.pdf', '').replace('_', ' ').replace('-', ' ')
    
    # Padroes conhecidos
    if "clear" in nome or "caldeira" in nome or "ap caldeira" in nome:
        return "Clear Tech"
    elif "flex" in nome or "gold" in nome or "flexgold" in nome:
        return "Flexgold"
    elif "onyx" in nome or "onyxtrade" in nome:
        return "Onyxtrade"
    elif "bmax" in nome or "b-max" in nome:
        return "BMAX"
    elif "aiker" in nome or "aitek" in nome:
        return "Aiker/Aitek"
    elif "delta" in nome:
        return "Delta"
    elif "lelong" in nome:
        return "Lelong"
    elif "celark" in nome:
        return "Celark"
    elif "it-blue" in nome or "it blue" in nome:
        return "IT-Blue"
    elif "eletromex" in nome:
        return "Eletromex"
    elif "bomvink" in nome:
        return "BOMVINK"
    elif "fafa" in nome:
        return "FAFA"
    elif "beleza" in nome:
        return "Beleza"
    elif "natal" in nome:
        return "Natal"
    elif "plantas" in nome:
        return "Plantas"
    elif "tv" in nome:
        return "TV"
    elif "ofertas" in nome:
        return "Ofertas"
    elif "ecommerce" in nome:
        return "Ecommerce"
    elif "novidade" in nome:
        return "Novidade"
    elif "controle" in nome or "lelong" in nome:
        return "Controle/Lelong"
    elif "carregadores" in nome:
        return "Carregadores"
    
    # Se não reconhece, usa as primeiras palavras do nome
    palavras = nome_base.split()[:3]
    return ' '.join(palavras).title() if palavras else "Fornecedor"


def extrair_texto_pdf_simples(caminho: Path) -> str:
    """Extrai texto de PDF (usando PyPDF2 ou pdfplumber)"""
    texto = ""
    
    try:
        import pdfplumber
        with pdfplumber.open(caminho) as pdf:
            for pagina in pdf.pages:
                t = pagina.extract_text()
                if t:
                    texto += t + "\n"
        return texto
    except:
        pass
    
    try:
        import PyPDF2
        with open(caminho, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for pagina in reader.pages:
                texto += pagina.extract_text() + "\n"
        return texto
    except:
        pass
    
    return texto

def extrair_produtos_do_texto(texto: str, fornecedor: str) -> List[Dict]:
    """Extrai produtos do texto do PDF"""
    produtos = []
    linhas = texto.split('\n')
    
    # Padrões para encontrar produtos
    for i, linha in enumerate(linhas):
        linha = linha.strip()
        if not linha or len(linha) < 5:
            continue
        
        produto = None
        
        # Padrão 1: Código + Descrição + Preço na mesma linha
        match = re.search(r'(\w{3,15})\s+(.+?)\s+R\$\s*([\d.,]+)', linha)
        if match:
            produto = {
                'codigo': match.group(1),
                'titulo': match.group(2).strip(),
                'preco': float(match.group(3).replace('.', '').replace(',', '.')),
                'fornecedor': fornecedor
            }
        
        # Padrão 2: Linha com preço
        elif 'R$' in linha and len(linha) > 20:
            preco_match = re.search(r'R\$\s*([\d.,]+)', linha)
            if preco_match:
                preco_str = preco_match.group(1).replace('.', '').replace(',', '.')
                try:
                    preco = float(preco_str)
                    # Tenta pegar descrição da linha anterior
                    desc = linha.replace(f'R$ {preco_match.group(0)}', '').strip()
                    if not desc and i > 0:
                        desc = linhas[i-1].strip()
                    
                    produto = {
                        'titulo': desc[:100],
                        'preco': preco,
                        'fornecedor': fornecedor
                    }
                except:
                    pass
        
        if produto:
            produtos.append(produto)
    
    return produtos

def processar_pdf(caminho: Path) -> pd.DataFrame:
    """Processa um PDF e retorna DataFrame"""
    logger.info(f"\n{'='*60}")
    logger.info(f"[PROCESSANDO] {caminho.name}")
    logger.info(f"{'='*60}")
    
    # Identifica fornecedor
    fornecedor = identificar_fornecedor(caminho.name)
    logger.info(f"[FORNECEDOR] {fornecedor}")
    
    # Extrai texto
    texto = extrair_texto_pdf_simples(caminho)
    logger.info(f"[TEXTO] Texto extraído: {len(texto)} caracteres")
    
    if not texto:
        logger.warning("[AVISO] Nenhum texto extraído")
        return pd.DataFrame()
    
    # Extrai produtos
    produtos = extrair_produtos_do_texto(texto, fornecedor)
    logger.info(f"[PRODUTOS] Encontrados: {len(produtos)}")
    
    if not produtos:
        return pd.DataFrame()
    
    # Cria DataFrame
    df = pd.DataFrame(produtos)
    df['fonte'] = caminho.name
    df['data_processamento'] = datetime.now()
    
    # Copia PDF para pasta do projeto
    destino_pdf = DESTINO / f"{fornecedor.replace(' ', '_')}.pdf"
    shutil.copy2(caminho, destino_pdf)
    logger.info(f"[COPIADO] PDF copiado para: {destino_pdf}")
    
    return df

def main():
    print("="*70)
    print("PROCESSAMENTO DE CATALOGOS - RADAR TONACHINA")
    print("="*70)
    print()
    
    # Encontra PDFs
    print(f"[PASTA] Buscando PDFs em: {DOWNLOADS}")
    pdfs = encontrar_pdfs_recentes(7)
    
    if not pdfs:
        print("[ERRO] Nenhum PDF encontrado na pasta Downloads nos ultimos 7 dias")
        print()
        print("Verifique:")
        print("1. Os PDFs estao na pasta Downloads?")
        print("2. Foram baixados recentemente?")
        return
    
    print(f"\n[OK] Encontrados {len(pdfs)} PDF(s)\n")
    
    # Processa cada PDF
    todos_produtos = []
    
    for pdf in pdfs:
        try:
            df = processar_pdf(pdf)
            if not df.empty:
                todos_produtos.append(df)
                
                # Salva CSV individual
                fornecedor = identificar_fornecedor(pdf.name)
                nome_csv = DESTINO / f"{fornecedor.replace(' ', '_')}.csv"
                df.to_csv(nome_csv, index=False, encoding='utf-8-sig')
                print(f"[SALVO] CSV salvo: {nome_csv}")
        except Exception as e:
            logger.error(f"Erro ao processar {pdf.name}: {e}")
    
    # Consolida tudo
    if todos_produtos:
        df_consolidado = pd.concat(todos_produtos, ignore_index=True)
        
        # Gera ID único para cada produto
        df_consolidado['id'] = df_consolidado.apply(
            lambda row: f"{row['fornecedor'][:3].upper()}{str(row.name).zfill(4)}", 
            axis=1
        )
        
        # Salva consolidado
        csv_consolidado = DESTINO / "catalogos_consolidados.csv"
        df_consolidado.to_csv(csv_consolidado, index=False, encoding='utf-8-sig')
        
        print("\n" + "="*70)
        print("[SUCESSO] PROCESSAMENTO CONCLUIDO!")
        print("="*70)
        print(f"\n[STATS] Total de produtos extraídos: {len(df_consolidado)}")
        print(f"\n[FORNECEDORES] Por fornecedor:")
        for forn, count in df_consolidado['fornecedor'].value_counts().items():
            print(f"   - {forn}: {count} produtos")
        
        print(f"\n[ARQUIVOS] Arquivos salvos em: {DESTINO.absolute()}")
        print(f"   - catalogos_consolidados.csv")
        
        print("\n[PROXIMO] Execute o pipeline de consolidação do sistema")
        print("   Ou abra os CSVs para revisar os dados extraídos")
    else:
        print("\n[ERRO] Nenhum produto extraído dos PDFs")
        print("\nPossíveis causas:")
        print("1. PDFs são imagens (não contêm texto selecionável)")
        print("2. Formato não reconhecido")
        print("3. Necessário OCR para extrair texto das imagens")

if __name__ == "__main__":
    main()
