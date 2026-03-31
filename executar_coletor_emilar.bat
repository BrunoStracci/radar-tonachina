@echo off
chcp 65001 >nul
cls

echo ==========================================
echo   COLETOR EMILAR - EXECUCAO MANUAL
echo ==========================================
echo.

REM Verifica se esta executando como administrador
net session >nul 2>&1
if %errorLevel% == 0 (
    echo [INFO] Executando como administrador
) else (
    echo [AVISO] Nao esta como administrador. Algumas funcoes podem falhar.
)
echo.

REM Define caminhos
set "PASTA_PROJETO=C:\Users\bruno\CascadeProjects\radar_tonachina"
set "SCRIPT_PS1=agendador_coletor_emilar.ps1"

REM Verifica se PowerShell esta disponivel
where powershell >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERRO] PowerShell nao encontrado!
    pause
    exit /b 1
)

REM Pergunta se quer modo forcado
echo Deseja executar em modo FORCADO (ignorar cache)?
echo 1 - Sim (forcar recolecao completa)
echo 2 - Nao (modo normal)
echo.
set /p opcao="Escolha (1 ou 2): "

if "%opcao%"=="1" (
    echo.
    echo [INFO] Executando em modo FORCADO...
    powershell -ExecutionPolicy Bypass -File "%PASTA_PROJETO%\%SCRIPT_PS1%" -ForcarRecolcao
) else (
    echo.
    echo [INFO] Executando em modo NORMAL...
    powershell -ExecutionPolicy Bypass -File "%PASTA_PROJETO%\%SCRIPT_PS1%"
)

echo.
echo ==========================================
echo   EXECUCAO FINALIZADA
set "HORA=%time:~0,8%"
echo   Hora: %HORA%
echo ==========================================
echo.
echo Pressione qualquer tecla para sair...
pause >nul
