# Script: agendador_coletor_emilar.ps1
# Descrição: Executa o coletor Emilar diariamente às 03:00 AM com logging
# Uso: Agendado via Windows Task Scheduler para 03:00 AM

param(
    [switch]$ForcarRecolcao = $false
)

# Configurações
$PastaProjeto = "C:\Users\bruno\CascadeProjects\radar_tonachina\modulo02_motor_de_busca"
$PastaLogs = "C:\Users\bruno\CascadeProjects\radar_tonachina\dados\logs"
$ScriptPython = "coletor_emilar_v1.py"
$PythonExe = "C:\Users\bruno\AppData\Local\Programs\Python\Python312\python.exe"

# Cria pasta de logs se não existir
if (!(Test-Path $PastaLogs)) {
    New-Item -ItemType Directory -Path $PastaLogs -Force | Out-Null
}

# Nome do arquivo de log com timestamp
$Timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$ArquivoLog = Join-Path $PastaLogs "coleta_emilar_diaria_$Timestamp.log"

# Monta argumentos
$Argumentos = "--headless"
# Nota: Coletor Emilar nao suporta --force, ignora parametro ForcarRecolcao

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "COLETOR EMILAR - EXECUÇÃO AUTOMÁTICA" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Data/Hora: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Green
Write-Host "Modo: $(if ($ForcarRecolcao) { 'FORÇADO' } else { 'NORMAL' })" -ForegroundColor Yellow
Write-Host "Log: $ArquivoLog" -ForegroundColor Gray
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Executa o coletor
try {
    Set-Location $PastaProjeto
    
    Write-Host "Iniciando coleta Emilar..." -ForegroundColor Yellow
    
    # Executa Python e captura saída
    & $PythonExe $ScriptPython $Argumentos.Split(' ') 2>&1 | Tee-Object -FilePath $ArquivoLog
    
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
    Get-ChildItem -Path $PastaLogs -Filter "coleta_emilar_diaria_*.log" | 
        Where-Object { $_.LastWriteTime -lt $Limite } | 
        Remove-Item -Force
    Write-Host "Logs antigos (>30 dias) removidos." -ForegroundColor Gray
} catch {
    Write-Host "Aviso: Não foi possível limpar logs antigos." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Fim da execução: $(Get-Date -Format 'HH:mm:ss')" -ForegroundColor Green
