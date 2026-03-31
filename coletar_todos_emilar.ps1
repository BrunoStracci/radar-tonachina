# Script PowerShell para coleta COMPLETA de produtos Emilar
# Windows

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  COLETA COMPLETA - EMILAR" -ForegroundColor Cyan
Write-Host "  Todos os produtos de todas as categorias" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar diretório
Write-Host "[1] Verificando ambiente..." -ForegroundColor Yellow
if (-not (Test-Path "modulo02_motor_de_busca")) {
    Write-Host "Erro: Diretorio modulo02_motor_de_busca nao encontrado" -ForegroundColor Red
    exit 1
}
Write-Host "  ✓ Ambiente OK" -ForegroundColor Green

# Verificar coletor
Write-Host ""
Write-Host "[2] Verificando coletor..." -ForegroundColor Yellow
$coletor = "modulo02_motor_de_busca\coletor_emilar_v1.py"
if (-not (Test-Path $coletor)) {
    Write-Host "Erro: Coletor nao encontrado" -ForegroundColor Red
    exit 1
}
Write-Host "  ✓ Coletor encontrado" -ForegroundColor Green

# Mostrar categorias
Write-Host ""
Write-Host "[3] Categorias configuradas:" -ForegroundColor Yellow
$content = Get-Content $coletor -Raw
$categorias = [regex]::Matches($content, '\("(\d+)",\s*"([^"]+)"\)')
foreach ($cat in $categorias) {
    Write-Host "  - $($cat.Groups[2].Value) (path: $($cat.Groups[1].Value))" -ForegroundColor Gray
}

# Executar coleta completa
Write-Host ""
Write-Host "[4] Iniciando coleta COMPLETA..." -ForegroundColor Yellow
Write-Host "  Estimativa: ~2000 produtos" -ForegroundColor Gray
Write-Host "  Tempo estimado: 15-20 minutos" -ForegroundColor Gray
Write-Host ""

$pythonCode = @'
import asyncio
import sys
sys.path.insert(0, 'modulo02_motor_de_busca')
from coletor_emilar_v1 import ColetorEmilar

async def main():
    coletor = ColetorEmilar()
    # limite_por_categoria=None = sem limite (todos os produtos)
    await coletor.coletar_todos(limite_por_categoria=None)

asyncio.run(main())
'@

$pythonCode | python -

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  COLETA FINALIZADA!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan

# Verificar resultado
Write-Host ""
Write-Host "[5] Verificando arquivos gerados..." -ForegroundColor Yellow

$emilarDir = "dados\planilhas\emilar"
$planilhasDir = "dados\planilhas"

if (Test-Path $emilarDir) {
    $arquivos = Get-ChildItem "$emilarDir\*.csv" | Sort-Object LastWriteTime -Descending | Select-Object -First 3
} else {
    $arquivos = Get-ChildItem "$planilhasDir\*.csv" | Sort-Object LastWriteTime -Descending | Select-Object -First 3
}

foreach ($arq in $arquivos) {
    $tamanho = [math]::Round($arq.Length / 1KB, 2)
    Write-Host "  ✓ $($arq.Name) - $tamanho KB" -ForegroundColor Green
}

Write-Host ""
Write-Host "Arquivos salvos em: dados/planilhas/" -ForegroundColor Gray
