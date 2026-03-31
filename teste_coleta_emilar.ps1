# Script PowerShell para teste de coleta Emilar (200 produtos)
# Autor: Sistema de Coleta Tonachina
# Data: 2026-03-30

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  COLETA EMILAR - TESTE (200 PRODUTOS)" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se estamos no diretório correto
$dirAtual = Get-Location
Write-Host "Diretório atual: $dirAtual" -ForegroundColor Gray

# Verificar estrutura de diretórios
Write-Host "`n[1] Verificando estrutura..." -ForegroundColor Yellow

$diretorios = @(
    "modulo02_motor_de_busca",
    "dados\planilhas",
    "dados\debug",
    "scripts"
)

foreach ($dir in $diretorios) {
    if (Test-Path $dir) {
        Write-Host "  ✓ $dir" -ForegroundColor Green
    } else {
        Write-Host "  ✗ $dir (não encontrado)" -ForegroundColor Red
    }
}

# Verificar arquivo do coletor
Write-Host "`n[2] Verificando coletor..." -ForegroundColor Yellow
$coletorPath = "modulo02_motor_de_busca\coletor_emilar_v1.py"
if (Test-Path $coletorPath) {
    $linhas = (Get-Content $coletorPath).Count
    Write-Host "  ✓ Coletor encontrado ($linhas linhas)" -ForegroundColor Green
} else {
    Write-Host "  ✗ Coletor não encontrado!" -ForegroundColor Red
    exit 1
}

# Mostrar categorias configuradas
Write-Host "`n[3] Categorias configuradas:" -ForegroundColor Yellow
$conteudo = Get-Content $coletorPath -Raw
$categorias = [regex]::Matches($conteudo, '\("(\d+)",\s*"([^"]+)"\)') | ForEach-Object {
    "  - $($_.Groups[2].Value) (path: $($_.Groups[1].Value))"
}
$categorias | Select-Object -First 15 | ForEach-Object { Write-Host $_ -ForegroundColor Gray }
if ($categorias.Count -gt 15) {
    Write-Host "  ... e mais $($categorias.Count - 15) categorias" -ForegroundColor Gray
}

# Executar coleta de teste
Write-Host "`n[4] Iniciando coleta de teste (10 produtos por categoria)..." -ForegroundColor Yellow
Write-Host "  Limite: ~320 produtos (32 categorias x 10)" -ForegroundColor Gray
Write-Host ""

$comando = @"
import asyncio
import sys
sys.path.insert(0, 'modulo02_motor_de_busca')
from coletor_emilar_v1 import ColetorEmilar

async def main():
    coletor = ColetorEmilar()
    await coletor.coletar_todos(limite_por_categoria=10)

asyncio.run(main())
"@

try {
    $comando | python -
    
    Write-Host "`n==========================================" -ForegroundColor Cyan
    Write-Host "  COLETA CONCLUÍDA!" -ForegroundColor Green
    Write-Host "==========================================" -ForegroundColor Cyan
    
    # Verificar CSV gerado
    Write-Host "`n[5] Verificando arquivos gerados..." -ForegroundColor Yellow
    $csvs = Get-ChildItem "dados\planilhas\*.csv" | Sort-Object LastWriteTime -Descending | Select-Object -First 3
    
    if ($csvs) {
        foreach ($csv in $csvs) {
            $linhas = (Get-Content $csv.FullName).Count
            $tamanho = [math]::Round($csv.Length / 1KB, 2)
            Write-Host "  ✓ $($csv.Name)" -ForegroundColor Green
            Write-Host "    Local: $($csv.FullName)" -ForegroundColor Gray
            Write-Host "    Linhas: $linhas | Tamanho: $tamanho KB" -ForegroundColor Gray
            Write-Host ""
        }
    } else {
        Write-Host "  Nenhum CSV encontrado em dados\planilhas\" -ForegroundColor Red
    }
    
} catch {
    Write-Host "`n==========================================" -ForegroundColor Red
    Write-Host "  ERRO NA COLETA!" -ForegroundColor Red
    Write-Host "==========================================" -ForegroundColor Red
    Write-Host "Mensagem: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "`nPressione qualquer tecla para sair..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
