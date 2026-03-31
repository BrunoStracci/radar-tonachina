#!/bin/bash
# Script Shell para coleta COMPLETA de produtos Emilar
# Linux/Mac/WSL

echo "=========================================="
echo "  COLETA COMPLETA - EMILAR"
echo "  Todos os produtos de todas as categorias"
echo "=========================================="
echo ""

# Verificar diretório
echo "[1] Verificando ambiente..."
if [ ! -d "modulo02_motor_de_busca" ]; then
    echo "Erro: Diretorio modulo02_motor_de_busca nao encontrado"
    exit 1
fi
echo "  ✓ Ambiente OK"

# Verificar coletor
echo ""
echo "[2] Verificando coletor..."
if [ ! -f "modulo02_motor_de_busca/coletor_emilar_v1.py" ]; then
    echo "Erro: Coletor nao encontrado"
    exit 1
fi
echo "  ✓ Coletor encontrado"

# Mostrar categorias
echo ""
echo "[3] Categorias configuradas:"
grep -E '^\s*\("[0-9]+"' modulo02_motor_de_busca/coletor_emilar_v1.py | head -20
echo ""

# Executar coleta completa
echo "[4] Iniciando coleta COMPLETA..."
echo "  Estimativa: ~2000 produtos"
echo "  Tempo estimado: 15-20 minutos"
echo ""

cd modulo02_motor_de_busca

python3 -c "
import asyncio
import sys
sys.path.insert(0, '.')
from coletor_emilar_v1 import ColetorEmilar

async def main():
    coletor = ColetorEmilar()
    # limite_por_categoria=None = sem limite (todos os produtos)
    await coletor.coletar_todos(limite_por_categoria=None)

asyncio.run(main())
"

echo ""
echo "=========================================="
echo "  COLETA FINALIZADA!"
echo "=========================================="

# Verificar resultado
echo ""
echo "[5] Verificando arquivos gerados..."
if [ -d "../dados/planilhas/emilar" ]; then
    ls -lh ../dados/planilhas/emilar/*.csv | tail -5
else
    ls -lh ../dados/planilhas/*.csv | tail -5
fi

echo ""
echo "Arquivos CSV salvos em: dados/planilhas/"
