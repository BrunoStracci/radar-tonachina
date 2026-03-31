@echo off
chcp 65001 >nul
echo ========================================
echo COLETOR ZEINIMPORT - EXECUCAO AUTOMATICA
echo ========================================
echo Data/Hora: %date% %time%
echo.

:: Verifica se o argumento --force foi passado
set FORCAR=
if /I "%~1"=="--force" set FORCAR=-ForcarRecolcao

:: Executa o script PowerShell
powershell -ExecutionPolicy Bypass -File "%~dp0agendador_coletor_zeinimport.ps1" %FORCAR%

if %ERRORLEVEL% neq 0 (
    echo.
    echo ========================================
    echo ERRO NA EXECUCAO DO COLETOR
    echo ========================================
    pause
    exit /b 1
)

echo.
echo ========================================
echo COLETA FINALIZADA
echo ========================================
