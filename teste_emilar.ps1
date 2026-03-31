# Script PowerShell para teste de coleta Emilar
Write-Host "COLETA EMILAR - TESTE" -ForegroundColor Cyan

# Verificar coletor
$coletor = "modulo02_motor_de_busca\coletor_emilar_v1.py"
if (Test-Path $coletor) {
    Write-Host "Coletor encontrado" -ForegroundColor Green
} else {
    Write-Host "Coletor nao encontrado" -ForegroundColor Red
    exit
}

# Executar coleta
Write-Host "Iniciando coleta de teste (10 produtos/categoria)..." -ForegroundColor Yellow

$pythonCode = @'
import asyncio
import sys
sys.path.insert(0, 'modulo02_motor_de_busca')
from coletor_emilar_v1 import ColetorEmilar

async def main():
    coletor = ColetorEmilar()
    await coletor.coletar_todos(limite_por_categoria=10)

asyncio.run(main())
'@

$pythonCode | python -

Write-Host "Coleta finalizada!" -ForegroundColor Green
