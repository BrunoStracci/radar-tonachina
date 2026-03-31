# Script PowerShell para coleta COMPLETA de produtos Emilar
# Windows

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  COLETA COMPLETA - EMILAR" -ForegroundColor Cyan
Write-Host "  Todos os produtos de todas as categorias" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar diretorio
Write-Host "[1] Verificando ambiente..." -ForegroundColor Yellow
if (-not (Test-Path "modulo02_motor_de_busca")) {
    Write-Host "Erro: Diretorio nao encontrado" -ForegroundColor Red
    exit 1
}
Write-Host "  OK" -ForegroundColor Green

# Verificar coletor
Write-Host ""
Write-Host "[2] Verificando coletor..." -ForegroundColor Yellow
if (-not (Test-Path "modulo02_motor_de_busca\coletor_emilar_v1.py")) {
    Write-Host "Erro: Coletor nao encontrado" -ForegroundColor Red
    exit 1
}
Write-Host "  OK" -ForegroundColor Green

# Executar coleta
Write-Host ""
Write-Host "[3] Iniciando coleta COMPLETA..." -ForegroundColor Yellow
Write-Host "  Estimativa: ~2000 produtos" -ForegroundColor Gray
Write-Host "  Tempo: 15-20 minutos" -ForegroundColor Gray
Write-Host ""

$code = @'
import asyncio
import sys
sys.path.insert(0, 'modulo02_motor_de_busca')
from coletor_emilar_v1 import ColetorEmilar

async def main():
    coletor = ColetorEmilar()
    await coletor.coletar_todos(limite_por_categoria=None)

asyncio.run(main())
'@

$code | python -

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  COLETA FINALIZADA" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Arquivos em: dados\planilhas\" -ForegroundColor Gray
