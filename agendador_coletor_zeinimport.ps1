# Script: agendador_coletor_zeinimport.ps1
# Descrição: Executa o coletor Zeinimport diariamente às 04:00 AM com logging
# Uso: Agendado via Windows Task Scheduler para 04:00 AM

param(
    [switch]$ForcarRecolcao = $false
)

# Configurações
$PastaProjeto = "c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\modulo02_motor_de_busca"
$PastaLogs = "c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\dados\logs"
$ScriptPython = "coletor_zeinimport_v11.py"

# Cria pasta de logs se não existir
if (!(Test-Path $PastaLogs)) {
    New-Item -ItemType Directory -Path $PastaLogs -Force | Out-Null
}

# Nome do arquivo de log com timestamp
$Timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$ArquivoLog = Join-Path $PastaLogs "coleta_zeinimport_diaria_$Timestamp.log"

# Monta argumentos
$Argumentos = ""
if ($ForcarRecolcao) {
    $Argumentos += " --force"
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "COLETOR ZEINIMPORT - EXECUÇÃO AUTOMÁTICA" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Data/Hora: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Green
Write-Host "Modo: $(if ($ForcarRecolcao) { 'FORÇADO' } else { 'NORMAL' })" -ForegroundColor Yellow
Write-Host "Log: $ArquivoLog" -ForegroundColor Gray
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Executa o coletor
try {
    Set-Location $PastaProjeto
    
    Write-Host "Iniciando coleta Zeinimport..." -ForegroundColor Yellow
    
    # Executa Python e captura saída
    & python $ScriptPython $Argumentos.Split(' ') 2>&1 | Tee-Object -FilePath $ArquivoLog
    
    $ExitCode = $LASTEXITCODE
    
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
    
    if ($ExitCode -eq 0) {
        Write-Host "COLETA CONCLUÍDA COM SUCESSO" -ForegroundColor Green
    } else {
        Write-Host "COLETA FINALIZADA COM ERROS (Código: $ExitCode)" -ForegroundColor Red
    }
    
    Write-Host "Log salvo em: $ArquivoLog" -ForegroundColor Gray
    Write-Host "========================================" -ForegroundColor Cyan
    
} catch {
    Write-Host "ERRO CRÍTICO: $_" -ForegroundColor Red
    "ERRO: $_" | Out-File -FilePath $ArquivoLog -Append
    exit 1
}

# Limpa logs antigos (mantém últimos 30 dias)
try {
    $Limite = (Get-Date).AddDays(-30)
    Get-ChildItem -Path $PastaLogs -Filter "coleta_zeinimport_diaria_*.log" | 
        Where-Object { $_.LastWriteTime -lt $Limite } | 
        Remove-Item -Force
    Write-Host "Logs antigos (>30 dias) removidos." -ForegroundColor Gray
} catch {
    Write-Host "Aviso: Não foi possível limpar logs antigos." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Fim da execução: $(Get-Date -Format 'HH:mm:ss')" -ForegroundColor Green
