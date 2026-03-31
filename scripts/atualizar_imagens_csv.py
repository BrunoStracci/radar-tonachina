#!/usr/bin/env python3
"""
Atualiza a planilha Zeinimport com URLs de imagem faltantes
"""
import csv
from datetime import datetime

# Caminho do arquivo
arquivo_csv = r'c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\dados\planilhas\fornecedor_zeinimport_2026-03-30.csv'

print("=" * 60)
print("ATUALIZANDO URLs DE IMAGEM NA PLANILHA ZEINIMPORT")
print("=" * 60)

# Lê o CSV
produtos_atualizados = 0
linhas = []

with open(arquivo_csv, 'r', encoding='utf-8') as f:
    reader = csv.reader(f, delimiter=';')
    header = next(reader)
    linhas.append(header)
    
    # Encontra índice da coluna imagem
    idx_imagem = header.index('imagem') if 'imagem' in header else 12
    idx_codigo = header.index('codigo') if 'codigo' in header else 2
    
    for row in reader:
        if len(row) > idx_imagem:
            codigo = row[idx_codigo] if idx_codigo < len(row) else ''
            imagem_atual = row[idx_imagem] if idx_imagem < len(row) else ''
            
            # Se não tem imagem e tem código, gera URL
            if not imagem_atual and codigo:
                url_imagem = f"https://zeinimports.agilecdn.com.br/{codigo}_thumb_1.jpg"
                row[idx_imagem] = url_imagem
                produtos_atualizados += 1
        
        linhas.append(row)

# Salva o CSV atualizado com novo nome
from datetime import datetime
timestamp = datetime.now().strftime('%H%M%S')
arquivo_saida = arquivo_csv.replace('.csv', f'_com_imagens_{timestamp}.csv')

with open(arquivo_saida, 'w', encoding='utf-8', newline='') as f:
    writer = csv.writer(f, delimiter=';')
    writer.writerows(linhas)

print(f"\n✅ Planilha atualizada com sucesso!")
print(f"   Total de produtos: {len(linhas) - 1}")
print(f"   URLs de imagem adicionadas: {produtos_atualizados}")
print(f"\nArquivo de saída: {arquivo_saida}")
print("=" * 60)
