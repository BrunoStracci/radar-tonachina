#!/usr/bin/env python3
"""Processa um catálogo PDF individual"""
import sys
from pathlib import Path

# Adicionar módulo ao path
sys.path.insert(0, r'C:\Users\bruno\CascadeProjects\radar_tonachina\modulo02_motor_de_busca')
from coletor_pdf_v1 import CatalogoPDFColetor

def processar_catalogo(pdf_path, fornecedor):
    """Processa um catálogo PDF e gera CSV"""
    pdf_path = Path(pdf_path)
    
    if not pdf_path.exists():
        print(f'ERRO: PDF não encontrado: {pdf_path}')
        return 0
    
    print(f'Processando: {fornecedor}')
    print(f'Arquivo: {pdf_path.name}')
    print('-' * 60)
    
    try:
        coletor = CatalogoPDFColetor(
            fornecedor=fornecedor,
            perfil='generico',
            api_key='AIzaSyDOzEtgWo2wyYw93IrIdqPFTNeWAyYxd-w',
            pular_paginas_em_cache=False
        )
        produtos = coletor.processar_pdf(pdf_path)
        csv_path = coletor.exportar_csv()
        print(f'\n[OK] {len(produtos)} produtos extraídos')
        print(f'CSV: {csv_path}')
        return len(produtos)
    except Exception as e:
        print(f'\n[ERRO] {e}')
        return 0

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--pdf', required=True, help='Caminho do PDF')
    parser.add_argument('--fornecedor', required=True, help='Nome do fornecedor')
    args = parser.parse_args()
    
    processar_catalogo(args.pdf, args.fornecedor)
