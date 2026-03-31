#!/usr/bin/env python3
"""
Organiza pastas e planilhas do projeto TONACHINA
"""
import os
import shutil
from datetime import datetime, timedelta
from pathlib import Path

# Caminho base
BASE_DIR = Path(r'c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA')
DADOS_DIR = BASE_DIR / 'dados'

print("=" * 60)
print("ORGANIZANDO PASTAS E PLANILHAS")
print("=" * 60)

# 1. Organiza planilhas por fornecedor
planilhas_dir = DADOS_DIR / 'planilhas'
print("\n[1] Organizando planilhas...")

# Cria subpastas por fornecedor
for fornecedor in ['zeinimport', 'clink']:
    pasta = planilhas_dir / fornecedor
    pasta.mkdir(exist_ok=True)
    print(f"   📁 {pasta.name}/")

# Move planilhas para pastas correspondentes
arquivos_movidos = 0
for arquivo in planilhas_dir.glob('*.csv'):
    nome = arquivo.name.lower()
    if 'zeinimport' in nome:
        destino = planilhas_dir / 'zeinimport' / arquivo.name
        if arquivo != destino:
            try:
                shutil.copy2(str(arquivo), str(destino))
                arquivo.unlink()
                arquivos_movidos += 1
                print(f"   → zeinimport/{arquivo.name}")
            except Exception as e:
                print(f"   ⚠️  Erro ao mover {arquivo.name}: {e}")
    elif 'clink' in nome:
        destino = planilhas_dir / 'clink' / arquivo.name
        if arquivo != destino:
            try:
                shutil.copy2(str(arquivo), str(destino))
                arquivo.unlink()
                arquivos_movidos += 1
                print(f"   → clink/{arquivo.name}")
            except Exception as e:
                print(f"   ⚠️  Erro ao mover {arquivo.name}: {e}")
    elif 'todos_produtos' in nome:
        # Mantém na raiz
        pass

print(f"   ✅ {arquivos_movidos} planilhas organizadas")

# 2. Limpa logs antigos (mantém 7 dias)
logs_dir = DADOS_DIR / 'logs'
print("\n[2] Limpando logs antigos...")

limite = datetime.now() - timedelta(days=7)
logs_removidos = 0

for log_file in logs_dir.glob('*.log'):
    # Pega data do arquivo
    mtime = datetime.fromtimestamp(log_file.stat().st_mtime)
    if mtime < limite:
        log_file.unlink()
        logs_removidos += 1

print(f"   🗑️  {logs_removidos} logs antigos removidos")

# 3. Organiza arquivos de debug
debug_dir = DADOS_DIR / 'debug'
print("\n[3] Organizando arquivos de debug...")

# Cria subpastas
for subpasta in ['screenshots', 'html']:
    (debug_dir / subpasta).mkdir(exist_ok=True)

# Move arquivos
for arquivo in debug_dir.glob('*.png'):
    if arquivo.name != 'caminhao-basculante-metal.png':  # Mantém exemplo
        destino = debug_dir / 'screenshots' / arquivo.name
        shutil.move(str(arquivo), str(destino))

for arquivo in debug_dir.glob('*.html'):
    destino = debug_dir / 'html' / arquivo.name
    shutil.move(str(arquivo), str(destino))

print(f"   ✅ Arquivos de debug organizados")

# 4. Cria arquivo de resumo
print("\n[4] Criando resumo...")
resumo_file = DADOS_DIR / 'README_ESTRUTURA.md'
with open(resumo_file, 'w', encoding='utf-8') as f:
    f.write("""# Estrutura de Dados Organizada

## Planilhas
- `planilhas/zeinimport/` - Planilhas do fornecedor Zeinimport
- `planilhas/clink/` - Planilhas do fornecedor Clink
- `planilhas/todos_produtos.csv` - Consolidado geral

## Logs
- `logs/` - Logs das últimas 7 dias
- Logs antigos são removidos automaticamente

## Debug
- `debug/screenshots/` - Screenshots de debug
- `debug/html/` - HTML de páginas analisadas

## Cache
- `cache/` - Banco de dados SQLite para cache incremental
""")

print(f"   ✅ {resumo_file.name} criado")

print("\n" + "=" * 60)
print("ORGANIZAÇÃO CONCLUÍDA!")
print("=" * 60)
