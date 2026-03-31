# Script: agendador_coletor_utimix.ps1
# Descricao: Executa o coletor Utimix diariamente as 05:00 AM com logging
# Uso: Agendado via Windows Task Scheduler para 05:00 AM

param(
    [switch]$ForcarRecolcao = $false
)

# Configuracoes
$PastaProjeto = "C:\Users\bruno\CascadeProjects\radar_tonachina\modulo02_motor_de_busca"
$PastaLogs = "C:\Users\bruno\CascadeProjects\radar_tonachina\dados\logs"
$ScriptPython = "coletor_utimix_v1.py"
$PythonExe = "C:\Users\bruno\AppData\Local\Programs\Python\Python312\python.exe"

# Cria pasta de logs se nao existir
if (!(Test-Path $PastaLogs)) {
    New-Item -ItemType Directory -Path $PastaLogs -Force | Out-Null
}

# Nome do arquivo de log com timestamp
$Timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$ArquivoLog = Join-Path $PastaLogs "coleta_utimix_diaria_$Timestamp.log"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "COLETOR UTIMIX - EXECUCAO AUTOMATICA" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Data/Hora: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Green
Write-Host "Log: $ArquivoLog" -ForegroundColor Gray
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Executa o coletor
try {
    Set-Location $PastaProjeto

    Write-Host "Iniciando coleta Utimix..." -ForegroundColor Yellow

    & $PythonExe $ScriptPython 2>&1 | Tee-Object -FilePath $ArquivoLog

    $ExitCode = $LASTEXITCODE

    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan

    if ($ExitCode -eq 0) {
        Write-Host "COLETA CONCLUIDA COM SUCESSO" -ForegroundColor Green
    } else {
        Write-Host "COLETA FINALIZADA COM ERROS (Codigo: $ExitCode)" -ForegroundColor Red
    }

    Write-Host "Log salvo em: $ArquivoLog" -ForegroundColor Gray
    Write-Host "========================================" -ForegroundColor Cyan

} catch {
    Write-Host "ERRO CRITICO: $_" -ForegroundColor Red
    "ERRO: $_" | Out-File -FilePath $ArquivoLog -Append
    exit 1
}

# Limpa logs antigos (mantem ultimos 30 dias)
try {
    $Limite = (Get-Date).AddDays(-30)
    Get-ChildItem -Path $PastaLogs -Filter "coleta_utimix_diaria_*.log" |
        Where-Object { $_.LastWriteTime -lt $Limite } |
        Remove-Item -Force
    Write-Host "Logs antigos (>30 dias) removidos." -ForegroundColor Gray
} catch {
    Write-Host "Aviso: Nao foi possivel limpar logs antigos." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Fim da execucao: $(Get-Date -Format 'HH:mm:ss')" -ForegroundColor Green
